"""Schema cho lõi suy luận. CombinedDecision gộp parse + adjudicate thành 1 lần gọi LLM."""
from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class IntentFrame(BaseModel):
    action: str = Field(description="Hành động chính, ví dụ 'nhặt rồi đặt vào'")
    object: str = Field(description="Vật thể chính, ví dụ 'gấu bông'")
    target: Optional[str] = Field(default=None, description="Đích đến, ví dụ 'kệ'")
    negation: bool = Field(default=False, description="Câu có phủ định không")
    extra_clauses: List[str] = Field(default_factory=list)


class SlotMatch(BaseModel):
    action: bool
    object: bool
    target: bool


class RouteDecision(BaseModel):
    matched_skill_id: Optional[str] = Field(default=None)
    slot_match: SlotMatch
    confidence: float = Field(ge=0.0, le=1.0)
    reason_vi: str
    decision: Literal["execute", "clarify", "reject"]


class CombinedDecision(BaseModel):
    """Gộp IntentFrame + RouteDecision: LLM gọi 1 lần duy nhất."""
    # ── Parse ──
    action: str = Field(description="Hành động chính")
    object: str = Field(description="Vật thể chính")
    target: Optional[str] = Field(default=None, description="Đích đến nếu có")
    negation: bool = Field(default=False, description="Có phủ định không")
    extra_clauses: List[str] = Field(default_factory=list)

    # ── Adjudicate ──
    matched_skill_id: Optional[str] = Field(
        default=None,
        description="ID skill khớp từ danh sách ứng viên, hoặc null"
    )
    slot_match: SlotMatch = Field(description="So khớp theo từng slot")
    confidence: float = Field(ge=0.0, le=1.0, description="Độ tự tin 0..1")
    reason_vi: str = Field(description="Giải thích ngắn tiếng Việt")
    decision: Literal["execute", "clarify", "reject"]
