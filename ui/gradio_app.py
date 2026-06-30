"""
"""
import uuid
import traceback

import gradio as gr
from langchain_core.messages import HumanMessage, AIMessage

from rag_agent.graph import build_graph
import config

_graph = build_graph()

# ═══════════════════════════════════════════════════════════════════════════
# Reasoning panel builder
# ═══════════════════════════════════════════════════════════════════════════

def _bar(val: float, width: int = 10) -> str:
    filled = int(round(val * width))
    return "█" * filled + "░" * (width - filled)

def _ok(b: bool) -> str:
    return "✓" if b else "✗"

def _build_reasoning(state: dict) -> str:
    parts = []

    # [1] Câu hiểu được
    parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    parts.append("[1]  CÂU HIỂU ĐƯỢC")
    parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    parts.append(f"  {state.get('vi_text', '—')}\n")

    # [2] Khung ngữ nghĩa
    parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    parts.append("[2]  KHUNG NGỮ NGHĨA  (IntentFrame)")
    parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    frame = state.get("frame")
    if frame:
        for k in ["action", "object", "target", "negation", "extra_clauses"]:
            parts.append(f"  {k:<16} │ {frame.get(k, '—')}")
    else:
        parts.append("  (chưa có)")
    parts.append("")

    # [3] Ứng viên embedding
    parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    parts.append("[3]  ỨNG VIÊN EMBEDDING")
    parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    cands     = state.get("candidates", [])
    top_score = state.get("top_score", 0.0)
    if cands:
        for c in cands:
            if "skill" in c:
                sk    = c["skill"]
                sid   = sk.get("id", "?")
                label = sk.get("frame", {}).get("object", sk.get("canonical_prompt", sid))
            else:
                sid   = c.get("id", "?")
                label = c.get("name", c.get("canonical_prompt", sid))
            score  = c.get("score", 0.0)
            marker = " ◀ TOP" if score == top_score else ""
            parts.append(f"  [{sid}]{marker}")
            parts.append(f"    label        : {label}")
            parts.append(f"    cosine score : {_bar(score)} {score:.4f}")
        parts.append(f"\n  top_score = {top_score:.4f}   τ_high = {config.TAU_HIGH}   τ_low = {config.TAU_LOW}")
    else:
        parts.append("  (không tìm thấy ứng viên)")
    parts.append("")

    # [4] Phán quyết theo slot
    parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    parts.append("[4]  PHÁN QUYẾT THEO SLOT  (RouteDecision)")
    parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    dec = state.get("decision")
    if dec:
        sm   = dec.get("slot_match", {})
        conf = dec.get("confidence", 0.0)
        parts.append(f"  action  slot  │ {_ok(sm.get('action', False))}")
        parts.append(f"  object  slot  │ {_ok(sm.get('object', False))}")
        parts.append(f"  target  slot  │ {_ok(sm.get('target', False))}  (optional)")
        parts.append(f"  confidence    │ {_bar(conf)} {conf:.4f}")
        parts.append(f"  LLM decision  │ {dec.get('decision', '—')}")
        parts.append(f"  matched_id    │ {dec.get('matched_skill_id') or 'null'}")
        parts.append(f"  lý do         │ {dec.get('reason_vi', '—')}")
    else:
        parts.append("  (chưa có)")
    parts.append("")

    # [5] Cổng quyết định
    parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    parts.append("[5]  CỔNG QUYẾT ĐỊNH")
    parts.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    route = state.get("route", "")
    if dec:
        conf   = dec.get("confidence", 0.0)
        sm     = dec.get("slot_match", {})
        c_scr  = top_score >= config.TAU_HIGH
        c_cnf  = conf      >= config.TAU_HIGH
        c_slot = sm.get("action", False) and sm.get("object", False)
        parts.append(f"  top_score  {top_score:.4f} ≥ {config.TAU_HIGH}  →  {_ok(c_scr)}")
        parts.append(f"  confidence {conf:.4f} ≥ {config.TAU_HIGH}  →  {_ok(c_cnf)}")
        parts.append(f"  slot lõi (action ∧ object)   →  {_ok(c_slot)}")
        parts.append(f"  gate = {_ok(c_scr)} · {_ok(c_cnf)} · {_ok(c_slot)}")
        verdict = {
            "execute": "🟢  THỰC HIỆN  (dispatch → robot)",
            "clarify": "🟡  HỎI LẠI   (graph chờ câu tiếp)",
            "reject":  "🔴  TỪ CHỐI   (ngoài năng lực)",
        }.get(route, f"❓  {route or '(chưa quyết định)'}")
        parts.append(f"\n  ▶▶ PHÁN QUYẾT CUỐI:  {verdict}")
    else:
        parts.append(f"  route = {route or '(chưa có)'}")

    return "\n".join(parts)


def _last_ai(state: dict) -> str:
    for m in reversed(state.get("messages", [])):
        if isinstance(m, AIMessage):
            return m.content
        if getattr(m, "type", "") == "ai":
            return m.content
    return ""


# ═══════════════════════════════════════════════════════════════════════════
# Core handler
# ═══════════════════════════════════════════════════════════════════════════

def process_message(user_input: str, chat_history: list, thread_id: str):
    if not user_input.strip():
        return chat_history, _PLACEHOLDER, thread_id

    if not thread_id:
        thread_id = str(uuid.uuid4())

    cfg = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": config.GRAPH_RECURSION_LIMIT,
    }

    try:
        _graph.invoke({"messages": [HumanMessage(content=user_input)]}, cfg)
        snap  = _graph.get_state(cfg)
        vals  = snap.values
        reply = _last_ai(vals)
        rsn   = _build_reasoning(vals)

        if snap.next:
            nxt = snap.next[0]
            hints = {
                "confirm_execution":     "⏸  CHỜ XÁC NHẬN — gõ 'xác nhận' hoặc 'huỷ'",
                "request_clarification": "⏸  CHỜ LÀM RÕ  — gõ câu cụ thể hơn",
            }
            rsn  += f"\n\n{hints.get(nxt, f'⏸  DỪNG TẠI: {nxt}')}"
            reply = reply or hints.get(nxt, "Anh nói rõ hơn giúp tôi?")

    except Exception as exc:
        reply     = f"[LỖI] {exc}"
        rsn       = f"Traceback:\n{traceback.format_exc()}"
        thread_id = ""

    # Gradio 6 messages format: list of {"role": "user"/"assistant", "content": "…"}
    chat_history = chat_history + [
        {"role": "user",      "content": user_input},
        {"role": "assistant", "content": reply or "(không có phản hồi)"},
    ]
    return chat_history, rsn, thread_id


# ═══════════════════════════════════════════════════════════════════════════
# CSS & constants
# ═══════════════════════════════════════════════════════════════════════════

_CSS = """
#reason-box textarea {
    font-family: 'Courier New', Courier, monospace !important;
    font-size: 12.5px !important;
    background: #0d1117 !important;
    color: #c9d1d9 !important;
    line-height: 1.55 !important;
}
#send-btn  { background: #238636 !important; color: #fff !important; }
#reset-btn { background: #6e2626 !important; color: #fff !important; }
footer { display: none !important; }
"""

_PLACEHOLDER = """\
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
         PANEL SUY LUẬN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Gõ lệnh tiếng Việt bên trái.
Sau mỗi lượt panel này in:

[1]  CÂU HIỂU ĐƯỢC
[2]  KHUNG NGỮ NGHĨA
     action / object / target
     negation / extra_clauses
[3]  ỨNG VIÊN EMBEDDING + cosine score
[4]  PHÁN QUYẾT THEO SLOT  (✓ ✗)
[5]  CỔNG QUYẾT ĐỊNH
     gate = score · conf · slot
     → 🟢 THỰC HIỆN / 🟡 HỎI LẠI / 🔴 TỪ CHỐI

Kỹ năng hiện có (3 task):
  [box_cups_shelf_task]
  • lấy hộp trên kệ, bỏ cốc vào, mang về kệ
  [teddy_to_shelf]
  • nhặt gấu bông đặt lên kệ
  [bottle_to_bin]
  • bỏ chai nước vào thùng rác

Câu edge case:
  • lấy cái đó đi      ← mơ hồ → hỏi lại
  • đừng nhặt nữa      ← phủ định → từ chối
  • robot quét nhà     ← out-of-registry
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\
"""

_EXAMPLES = [
    # Task 1: box + cups + shelf
    ["lấy hộp trên kệ, bỏ cốc vào, mang về kệ"],
    ["đi lấy cái hộp ở kệ đặt xuống bàn bỏ mấy cái cốc vào rồi cất lên kệ lại"],
    # Task 2: teddy bear
    ["nhặt con gấu bông đặt lên kệ giúp tôi"],
    ["lấy con gấu bông trên bàn để lên kệ"],
    # Task 3: water bottle → bin
    ["bỏ chai nước vào thùng rác"],
    ["lấy chai nước trên bàn vứt vào thùng rác giúp tôi"],
    # Edge cases
    ["lấy cái đó đi"],            # coref / mơ hồ → clarify
    ["đừng nhặt gấu bông nữa"],   # negation → reject
    ["robot quét nhà"],           # out-of-registry → reject
    ["xác nhận"],
    ["huỷ"],
]


# ═══════════════════════════════════════════════════════════════════════════
# Gradio UI
# ═══════════════════════════════════════════════════════════════════════════

def launch():
    with gr.Blocks(title="S-VLA · Robot Control") as demo:

        thread_state = gr.State("")

        gr.Markdown(
            "## 🤖 S-VLA · Điều khiển robot bằng văn bản\n"
            "Cột trái: hội thoại &nbsp;│&nbsp; Cột phải: suy luận nội bộ của LLM"
        )

        with gr.Row(equal_height=True):

            # ── CHAT ────────────────────────────────────────────────────────
            with gr.Column(scale=5):
                chatbot = gr.Chatbot(
                    label="Hội thoại",
                    height=500,
                )
                with gr.Row():
                    txt = gr.Textbox(
                        placeholder="Nhập lệnh tiếng Việt… (Enter = gửi)",
                        show_label=False, scale=5, container=False, autofocus=True,
                    )
                    send_btn = gr.Button("Gửi ▶", scale=1, elem_id="send-btn",
                                         min_width=80)
                with gr.Row():
                    reset_btn = gr.Button("🔄 Phiên mới", elem_id="reset-btn",
                                           min_width=120)
                gr.Examples(examples=_EXAMPLES, inputs=[txt], label="Câu mẫu")

            # ── REASONING PANEL ──────────────────────────────────────────────
            with gr.Column(scale=5):
                gr.Markdown("### 🔍 Suy luận nội bộ")
                reason_box = gr.Textbox(
                    value=_PLACEHOLDER,
                    label="",
                    lines=30,
                    max_lines=60,
                    interactive=False,
                    elem_id="reason-box",
                )

        # ── wiring ──────────────────────────────────────────────────────────
        def _submit(user_input, history, tid):
            new_hist, rsn, new_tid = process_message(user_input, history, tid)
            return new_hist, rsn, new_tid, ""

        ins  = [txt, chatbot, thread_state]
        outs = [chatbot, reason_box, thread_state, txt]
        txt.submit(_submit, ins, outs)
        send_btn.click(_submit, ins, outs)

        def _reset():
            return [], _PLACEHOLDER, "", ""
        reset_btn.click(_reset, outputs=[chatbot, reason_box, thread_state, txt])

    return demo


if __name__ == "__main__":
    launch().launch(server_name="0.0.0.0", server_port=7860,
                    show_error=True, css=_CSS)