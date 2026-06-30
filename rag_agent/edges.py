"""Định tuyến có điều kiện."""
from typing import Literal
from rag_agent.nodes import State


def route_after_adjudicate(state: State) -> Literal["request_clarification", "confirm_execution", "report"]:
    return {
        "execute": "confirm_execution",
        "clarify": "request_clarification",
        "reject": "report",
    }[state["route"]]


def route_after_confirm(state: State) -> Literal["dispatch_vla", "report"]:
    return "dispatch_vla" if state.get("confirmed") else "report"