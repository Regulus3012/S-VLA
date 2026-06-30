"""
nodes.py — Kiến trúc 3 tầng xử lý lệnh robot

TẦNG 1: EMBEDDING FAST-PATH  (~0.2s)
  score ≥ 0.88 + không phủ định → execute thẳng, KHÔNG gọi LLM

TẦNG 2: SEMANTIC CACHE  (~0.5s)
  cosine ≥ 0.92 → trả kết quả cũ, KHÔNG gọi LLM
  cosine 0.75–0.92 → gọi LLM kèm hint

TẦNG 3: LLM  (~1.5–2s với qwen3:4b, think=False)
  1 lần gọi duy nhất: parse + adjudicate gộp (CombinedDecision)
  LLM đọc embedding_score để tự suy luận object có khớp không
  Retry tối đa 3 lần, fallback clarify nếu thất bại
"""
from typing import Optional, List
import numpy as np
import time

from langgraph.graph import MessagesState
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_ollama import ChatOllama

import config
from rag_agent.schemas import IntentFrame, RouteDecision, CombinedDecision, SlotMatch
from rag_agent import prompts
from rag_agent.tools import retrieve_candidates, get_registry
from core.policy_manager import PolicyManager
from core import dispatch

llm = ChatOllama(
    model=config.OLLAMA_MODEL,
    base_url=config.OLLAMA_BASE_URL,
    temperature=0,
    format="json",
    num_ctx=2048,    # prompt thông minh ~1100 tok + output 350 tok
    num_predict=350, # JSON output ~200-300 tok
    think=False,     # tắt <think> block của qwen3
    keep_alive=-1,   # giữ model trên GPU mãi, không unload sau 5 phút mặc định
)
policy = PolicyManager()

# ── phủ định tường minh (keyword-based) ──────────────────────────────────
# Chú ý: "thôi" KHÔNG có ở đây vì nó ambiguous:
#   "thôi làm đi" → confirm,  "thôi khỏi" → reject
# Chỉ giữ các compound form phủ định rõ ràng.
_NEGATION_WORDS = (
    "đừng", "đừng có", "chớ",
    "không", "không được", "không cần", "không nên", "không muốn",
    "thôi khỏi", "thôi đừng", "thôi bỏ",
    "khỏi", "bỏ qua",
    "dừng", "dừng lại", "ngừng", "ngưng", "ngừng lại",
    "stop",
    "hủy", "huỷ", "hủy bỏ", "huỷ bỏ",
    "tạm dừng", "tạm hoãn", "hoãn", "hoãn lại",
    "để sau", "làm sau", "để lúc khác",
    "nhầm", "nhầm rồi", "sai rồi", "ý tôi không phải",
    "chưa cần", "chưa phải",
    "khoan", "khoan đã", "đợi đã", "chờ đã", "chờ tôi",
)

# ── semantic negation KHÔNG có từ khóa — ép qua LLM (pattern E) ──────────
# Các câu này có cosine score cao với skill (đề cập đúng vật/hành động)
# nhưng ý nghĩa là "tôi tự làm / không cần robot".
_SEMANTIC_NEGATION_PATTERNS = (
    "tôi tự làm", "tự làm", "tôi làm", "để tôi làm",
    "tôi sẽ tự", "tôi tự",
    "thôi được rồi", "thôi vậy", "được rồi thôi",
    "không sao", "không cần đâu",
    "tôi tự dọn", "tôi tự lấy", "tôi tự nhặt", "tôi tự bỏ",
)

FAST_PATH_THRESHOLD = 0.88
MAX_RETRY = 3


def _has_negation(text: str) -> bool:
    t = text.lower()
    return (
        any(w in t for w in _NEGATION_WORDS)
        or any(w in t for w in _SEMANTIC_NEGATION_PATTERNS)
    )


def _fallback_clarify(reason: str = "Hệ thống không xử lý được, thử lại.") -> CombinedDecision:
    """Trả về clarify an toàn khi LLM thất bại."""
    return CombinedDecision(
        action="", object="", target=None,
        negation=False, extra_clauses=[],
        matched_skill_id=None,
        slot_match=SlotMatch(action=False, object=False, target=False),
        confidence=0.0,
        reason_vi=reason,
        decision="clarify",
    )


# ══════════════════════════════════════════════════════════════
# STATE
# ══════════════════════════════════════════════════════════════

class State(MessagesState):
    vi_text: str = ""
    candidates: List[dict] = []
    top_score: float = 0.0
    frame: Optional[dict] = None
    decision: Optional[dict] = None
    route: str = ""
    matched_skill: Optional[dict] = None
    confirmed: bool = False
    last_executed_skill_id: Optional[str] = None
    clarify_original_text: Optional[str] = None   # lệnh gốc trước khi clarify


# ══════════════════════════════════════════════════════════════
# SEMANTIC CACHE
# ══════════════════════════════════════════════════════════════

class SemanticCache:
    HIT_THRESHOLD  = 0.92
    HINT_THRESHOLD = 0.75
    MAX_SIZE       = 200

    def __init__(self):
        self._entries: list[dict] = []

    @staticmethod
    def _l2norm(v: np.ndarray) -> np.ndarray:
        n = np.linalg.norm(v)
        return v / max(n, 1e-8)

    def _embed(self, text: str) -> np.ndarray:
        vec = get_registry().embeddings.embed_query(text)
        return self._l2norm(np.array(vec, dtype=np.float32))

    def _cosine(self, a: np.ndarray, b: np.ndarray) -> float:
        return float(np.dot(a, b))

    def lookup(self, text: str) -> tuple[str, dict | None]:
        # Câu có phủ định ngữ nghĩa → KHÔNG dùng cache, ép xuống LLM (T3)
        if _has_negation(text):
            print("[cache] negation detected → force miss")
            return "miss", None
        if not self._entries:
            return "miss", None
        q = self._embed(text)
        best_score, best_entry = -1.0, None
        for entry in self._entries:
            s = self._cosine(q, entry["vec"])
            if s > best_score:
                best_score, best_entry = s, entry
        print(f"[cache] score={best_score:.4f}")
        if best_score >= self.HIT_THRESHOLD:
            return "hit", best_entry
        if best_score >= self.HINT_THRESHOLD:
            return "hint", best_entry
        return "miss", None

    def store(self, text: str, route: str, decision_dump: dict,
              matched_skill: Optional[dict], negation: bool):
        if route == "clarify":
            return
        if route == "reject" and negation:
            return
        vec = self._embed(text)
        for entry in self._entries:
            if self._cosine(vec, entry["vec"]) >= self.HIT_THRESHOLD:
                entry.update({
                    "route": route,
                    "decision_dump": decision_dump,
                    "matched_skill": matched_skill,
                })
                return
        self._entries.append({
            "vec": vec,
            "route": route,
            "decision_dump": decision_dump,
            "matched_skill": matched_skill,
            "negation": negation,
        })
        if len(self._entries) > self.MAX_SIZE:
            self._entries.pop(0)
        print(f"[cache] stored route={route} | total={len(self._entries)}")


_cache = SemanticCache()


# ══════════════════════════════════════════════════════════════
# NODES
# ══════════════════════════════════════════════════════════════

_COREF_HINTS = ("cái đó", "nó", "lại", "vừa nãy", "làm tiếp", "thế")

# Ngưỡng phán đoán "câu trả lời làm rõ": ngắn và không phải lệnh đầy đủ
_CLARIFY_REPLY_MAX_WORDS = 8


def understand(state: State):
    last = state["messages"][-1]
    text = (last.content or "").strip()

    # ── Clarify context: kết hợp câu trả lời ngắn với lệnh gốc ──────────
    original = state.get("clarify_original_text")
    if original and state.get("route") == "clarify":
        word_count = len(text.split())
        # Nếu user trả lời ngắn (cung cấp thêm thông tin, không phải lệnh mới)
        if word_count <= _CLARIFY_REPLY_MAX_WORDS and not _has_negation(text):
            # Thay "cái đó / thứ kia / nó" trong lệnh gốc bằng câu làm rõ của user
            merged = original
            for placeholder in ("cái đó", "thứ kia", "nó", "cái kia", "thứ đó"):
                if placeholder in merged.lower():
                    merged = merged.lower().replace(placeholder, text, 1)
                    break
            else:
                # Không có placeholder → ghép thêm vào sau
                merged = f"{original}, cụ thể là {text}"
            print(f"[understand] clarify merge: '{merged}'")
            return {"vi_text": merged}

    # ── Coref hint: "làm lại", "cái đó", v.v. ────────────────────────────
    last_id = state.get("last_executed_skill_id")
    if last_id and any(h in text.lower() for h in _COREF_HINTS):
        sk = get_registry().get(last_id)
        if sk:
            text = f"{text} (ngữ cảnh: lệnh trước là '{sk['canonical_prompt']}')"

    return {"vi_text": text}


def retrieve(state: State):
    cands = retrieve_candidates(state["vi_text"])
    top = cands[0]["score"] if cands else 0.0
    return {"candidates": cands, "top_score": top}


def parse_intent(state: State):
    # No-op: frame được tạo trong adjudicate (tầng 3)
    return {}


def _gate(d: RouteDecision, top_score: float) -> str:
    if d.decision == "reject":
        return "reject"
    if d.decision != "execute":
        return d.decision
    # Cần đồng thuận giữa LLM (confidence) và embedding (top_score):
    # LLM đã được dạy dùng embedding_score để suy luận,
    # nên nếu nó vẫn nói execute mà cả 2 tín hiệu đồng ý → execute.
    core_ok = d.slot_match.action and d.slot_match.object
    if d.confidence >= config.TAU_HIGH and core_ok:
        return "execute"
    return "clarify"


def _llm_combined(state: State, hint: dict | None = None) -> tuple[str, RouteDecision, dict]:
    """
    TẦNG 3: Gọi LLM 1 lần duy nhất.
    Retry MAX_RETRY lần, fallback clarify nếu vẫn thất bại.
    """
    combined = llm.with_structured_output(CombinedDecision, method="json_schema")

    hint_text = ""
    if hint:
        hint_text = (
            f"\n[GỢI Ý: lệnh tương tự → route={hint['route']}, "
            f"lý do={hint['decision_dump'].get('reason_vi', '')}]"
        )

    content = (
        f"Câu nói: {state['vi_text']}\n\n"
        f"KỸ NĂNG ỨNG VIÊN:\n{prompts.render_candidates(state['candidates'])}"
        f"{hint_text}"
    )

    result = None
    for attempt in range(MAX_RETRY):
        try:
            result = combined.invoke([
                SystemMessage(content=prompts.COMBINED_PROMPT),
                HumanMessage(content=content),
            ])
            if result is not None:
                break
        except Exception as e:
            print(f"[T3-LLM] attempt {attempt + 1}/{MAX_RETRY} failed: {e}")
            time.sleep(0.5)

    if result is None:
        print(f"[T3-LLM] tất cả {MAX_RETRY} lần thất bại → fallback clarify")
        result = _fallback_clarify()

    route_decision = RouteDecision(
        matched_skill_id=result.matched_skill_id,
        slot_match=result.slot_match,
        confidence=result.confidence,
        reason_vi=result.reason_vi,
        decision=result.decision,
    )
    frame = IntentFrame(
        action=result.action,
        object=result.object,
        target=result.target,
        negation=result.negation,
        extra_clauses=result.extra_clauses,
    )
    final_route = _gate(route_decision, state["top_score"])
    return final_route, route_decision, frame.model_dump()


def adjudicate(state: State):
    t0 = time.time()
    text      = state["vi_text"]
    top_score = state["top_score"]
    cands     = state["candidates"]

    # ══ TẦNG 1: EMBEDDING FAST-PATH ══════════════════════════
    if top_score >= FAST_PATH_THRESHOLD and cands and not _has_negation(text):
        top_cand = cands[0]
        sk       = top_cand.get("skill", top_cand)
        matched  = get_registry().get(sk.get("id"))
        if matched:
            print(f"[T1] score={top_score:.4f} → execute thẳng ({time.time()-t0:.3f}s)")
            reason = (f"Lệnh khớp trực tiếp với kỹ năng {matched['id']} "
                      f"(score {top_score:.2f}) và embedding score "
                      f"{top_score:.2f} ≥ {FAST_PATH_THRESHOLD}.")
            decision_dump = {
                "matched_skill_id": matched["id"],
                "slot_match": {"action": True, "object": True, "target": True},
                "confidence": top_score,
                "reason_vi": reason,
                "decision": "execute",
            }
            _cache.store(text, "execute", decision_dump, matched, False)
            msg = _user_message_raw("execute", reason, matched)
            return {
                "decision": decision_dump,
                "route": "execute",
                "matched_skill": matched,
                "clarify_original_text": None,
                "frame": {"action": "", "object": sk.get("id", ""),
                          "target": "", "negation": False, "extra_clauses": []},
                "messages": [AIMessage(content=f"[T1] {msg}")],
            }

    # ══ TẦNG 2: SEMANTIC CACHE ════════════════════════════════
    tier, entry = _cache.lookup(text)
    if tier == "hit":
        print(f"[T2] HIT ({time.time()-t0:.3f}s)")
        route        = entry["route"]
        matched      = entry["matched_skill"]
        decision_dmp = entry["decision_dump"]
        reason       = decision_dmp.get("reason_vi", "")
        neg_cached = entry.get("negation", False)
        msg = _user_message_raw(route, reason, matched, negation=neg_cached)
        return {
            "decision": decision_dmp,
            "route": route,
            "matched_skill": matched,
            "messages": [AIMessage(content=f"[T2] {msg}")],
        }

    # ══ TẦNG 3: LLM ══════════════════════════════════════════
    hint = entry if tier == "hint" else None
    print(f"[T3] {'HINT' if hint else 'MISS'} — gọi LLM...")

    final_route, d, frame_dump = _llm_combined(state, hint=hint)

    # Patch: LLM quên matched_skill_id
    if final_route == "execute" and not d.matched_skill_id:
        top = cands[0] if cands else None
        if top:
            sk = top.get("skill", top)
            d.matched_skill_id = sk.get("id")

    matched = get_registry().get(d.matched_skill_id) if d.matched_skill_id else None

    negation = frame_dump.get("negation", False)
    _cache.store(text, final_route, d.model_dump(), matched, negation)

    msg = _user_message_raw(final_route, d.reason_vi, matched, negation=negation)
    print(f"[T3] xong ({time.time()-t0:.2f}s)")

    # Lưu lệnh gốc khi clarify để kết hợp với câu trả lời tiếp theo
    clarify_text = text if final_route == "clarify" else None

    return {
        "decision": d.model_dump(),
        "route": final_route,
        "matched_skill": matched,
        "frame": frame_dump,
        "clarify_original_text": clarify_text,
        "messages": [AIMessage(content=msg)],
    }


def _user_message_raw(route: str, reason_vi: str, matched: Optional[dict],
                      negation: bool = False) -> str:
    if route == "execute" and matched:
        return (f"Đã hiểu: {reason_vi}\n"
                f"Sẽ gửi lệnh: \"{matched['canonical_prompt']}\".\n"
                f"Xác nhận thực hiện? (xác nhận / huỷ)")
    if route == "clarify":
        return f"Tôi chưa chắc. {reason_vi} Bạn nói rõ hơn giúp tôi?"
    if route == "reject":
        if negation:
            return f"Đã hiểu — không thực hiện. {reason_vi}"
        caps = prompts.render_capabilities(get_registry().skills)
        return f"Tôi không thực hiện được. {reason_vi}\nHiện robot làm được:\n{caps}"
    return reason_vi


# ---------- HITL: clarify ----------
def request_clarification(state: State):
    return {}


# ---------- HITL: confirm ----------
# Các từ/cụm xác nhận — dùng whole-word check để tránh false positive
# VD: "thực thi đi" không được match qua substring "đi"
_YES_EXACT = {
    "xác nhận", "ok", "đồng ý", "yes",
    "ừ", "ừa", "ừm",
    "được", "được rồi", "đúng rồi",
    "làm đi", "làm luôn đi", "bắt đầu đi", "cứ làm đi",
    "thực hiện", "thực hiện đi", "tiến hành",
    "chắc chắn", "chắc rồi",
    "có", "có ạ",
}
_YES_CONTAINS = (
    "xác nhận", "đồng ý", "ok", "yes",
    "làm đi", "làm luôn", "làm thôi",
    "bắt đầu", "tiến hành",
    "chắc chắn", "đúng rồi", "được rồi",
    "ừ ", "ừa", "ừm",        # thêm space sau "ừ" tránh "thừa"
)


def confirm_execution(state: State):
    last = state["messages"][-1].content.lower().strip()
    # Phủ định veto trước — nếu câu là từ chối thì không thể confirm
    if _has_negation(last):
        return {"confirmed": False}
    # Khớp exact hoặc contains
    confirmed = (
        last in _YES_EXACT
        or any(w in last for w in _YES_CONTAINS)
    )
    return {"confirmed": confirmed}


# ---------- dispatch ----------
def dispatch_vla(state: State):
    skill = state["matched_skill"]
    if policy.needs_switch(skill):
        pass
    policy.ensure(skill)
    dispatch.launch(skill)
    return {
        "last_executed_skill_id": skill["id"],
        "messages": [AIMessage(content=f"Đang thực hiện: \"{skill['canonical_prompt']}\".")],
    }


# ---------- report ----------
def report(state: State):
    if state.get("route") == "execute" and not state.get("confirmed"):
        return {"messages": [AIMessage(content="Đã huỷ.")]}
    return {}

