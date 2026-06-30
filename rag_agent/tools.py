"""Tool truy hồi ứng viên skill bằng embedding (tầng A thu hẹp)."""
from core.skill_registry import SkillRegistry

_registry: SkillRegistry | None = None


def get_registry() -> SkillRegistry:
    global _registry
    if _registry is None:
        _registry = SkillRegistry()
    return _registry


def retrieve_candidates(query: str) -> list[dict]:
    return get_registry().retrieve(query)