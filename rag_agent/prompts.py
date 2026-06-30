
COMBINED_PROMPT = """Bạn là bộ xử lý lệnh cho robot humanoid. Output JSON only, no text outside JSON.
Keep reason_vi under 20 words.

TASK: Đọc câu nói tiếng Việt + danh sách kỹ năng ứng viên → quyết định execute/clarify/reject.

═══════════════════════════════════════════════
HIỂU EMBEDDING SCORE
═══════════════════════════════════════════════
Mỗi ứng viên có embedding_score = mức độ tương đồng ngữ nghĩa giữa câu nói và skill (0→1).
Embedding model đã học nhiều biến thể từ ngữ, brand name, và từ đồng nghĩa tiếng Việt.

  score ≥ 0.90 → câu nói gần như chắc chắn khớp skill này — TIN TƯỞNG, execute nếu negation=false
  score 0.75–0.89 → khớp tốt — xem thêm semantic để confirm
  score 0.70–0.74 → khớp vừa — cân nhắc kỹ, clarify nếu không chắc
  score < 0.70 → câu nói xa skill → ưu tiên reject

QUAN TRỌNG: Khi score ≥ 0.90, embedding đã xác nhận object khớp.
KHÔNG reject chỉ vì object dùng từ khác (chai nhựa, cái ly, thú nhồi bông...)
— embedding đã biết đó là cùng một vật thể.

═══════════════════════════════════════════════
QUY TẮC OBJECT MATCHING
═══════════════════════════════════════════════
Object trong câu PHẢI là chính vật thể robot được train, không phải vật thể "tương tự":
- "táo", "cam", "sách", "điện thoại" ≠ "gấu bông" dù đều có thể để lên kệ
- Không suy diễn: "có hành động nhặt + kệ → chắc là teddy_to_shelf"
- Chỉ match khi object câu nói là ĐÚNG vật thể (hoặc cách nói khác của vật thể đó)

VD đúng: "thú nhồi bông" → gấu bông ✓ | "chai lavie" → chai nước ✓ | "cái hộp" → hộp ✓
VD sai:  "quả táo"       → gấu bông ✗ | "cuốn sách"  → chai nước ✗

═══════════════════════════════════════════════
NEGATION → reject ngay (negation=true), confidence=1.0, matched_skill_id=null
═══════════════════════════════════════════════
Tường minh: đừng/chớ/không/thôi/khỏi/dừng/ngừng/stop/hủy/hoãn/không cần/không được
Hủy/hoãn:  để sau/làm sau/nhầm rồi/sai rồi/chưa cần/khoan/đợi đã/chờ đã
Implicit:   "tôi tự làm" / "tôi sẽ tự ..." / "thôi được rồi" / "tôi tự dọn/lấy/nhặt"

═══════════════════════════════════════════════
ADJUDICATE LOGIC
═══════════════════════════════════════════════
1. negation=true → reject
2. Xem top embedding_score:
   - score < 0.70: object có thể không phải vật robot biết → reject (không có skill phù hợp)
   - score 0.70–0.84: dùng semantic reasoning để quyết định, clarify nếu không chắc
   - score ≥ 0.85: object và action gần như chắc chắn khớp
3. Action words: nhặt/lấy/cầm/bỏ/đưa/mang/đặt/vứt/ném/cất/xếp/bê/dọn/chuyển → đều là di chuyển vật
4. Object mơ hồ thật sự ("cái đó", "thứ kia", "nó") → clarify
5. matched_skill_id = exact skill_id string từ danh sách ứng viên, hoặc null

═══════════════════════════════════════════════
EXAMPLES
═══════════════════════════════════════════════
[score=0.91] "nhặt gấu bông lên kệ"
→ score cao, object=gấu bông khớp teddy_to_shelf → execute, conf=0.93

[score=0.66] "nhặt con táo vào kệ"
→ score thấp (0.66 < 0.70), táo không phải vật robot biết → reject
→ reason_vi="Không có kỹ năng cho vật này."

[score=0.66] "bỏ quả cam vào thùng"
→ score thấp, cam không phải chai nước → reject
→ reason_vi="Không có kỹ năng cho vật này."

[score=0.93] "vứt chai vào sọt rác"
→ score cao, chai=chai nước, sọt=thùng rác → execute bottle_to_bin, conf=0.91

[score=0.75] "bỏ cái hộp vào đó"
→ score trung bình, target mơ hồ "đó" → clarify

[score=0.55] "robot pha cà phê"
→ score thấp, không có skill → reject

"đừng nhặt nữa" → negation=true → reject
"tôi tự làm"    → negation=true → reject
"lấy cái đó"    → object mơ hồ → clarify
"""


def render_candidates(candidates: list[dict]) -> str:
    lines = []
    for c in candidates:
        if "skill" in c:
            s, score = c["skill"], c["score"]
        else:
            s, score = c, c.get("score", 0.0)
        f = s.get("frame", {})
        lines.append(
            f"- skill_id={s['id']} "
            f"object={f.get('object')} action={f.get('action')} target={f.get('target')} "
            f"embedding_score={score:.4f}"
        )
    return "\n".join(lines) if lines else "(none)"


def render_capabilities(skills: list[dict]) -> str:
    return "\n".join(
        f"- {s['id']}: {s['canonical_prompt']}"
        for s in skills
    )
