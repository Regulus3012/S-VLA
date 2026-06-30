"""Lắp ráp StateGraph. interrupt_before tại 2 cửa human-in-the-loop."""
from langgraph.graph import START, END, StateGraph
from langgraph.checkpoint.memory import InMemorySaver

from rag_agent.nodes import (
    State, understand, retrieve, parse_intent, adjudicate,
    request_clarification, confirm_execution, dispatch_vla, report,
)
from rag_agent.edges import route_after_adjudicate, route_after_confirm


def build_graph():
    b = StateGraph(State)
    b.add_node(understand)
    b.add_node(retrieve)
    b.add_node(parse_intent)
    b.add_node(adjudicate)
    b.add_node(request_clarification)
    b.add_node(confirm_execution)
    b.add_node(dispatch_vla)
    b.add_node(report)

    b.add_edge(START, "understand")
    b.add_edge("understand", "retrieve")
    b.add_edge("retrieve", "parse_intent")
    b.add_edge("parse_intent", "adjudicate")
    b.add_conditional_edges("adjudicate", route_after_adjudicate)
    b.add_edge("request_clarification", "understand")          # loop sau khi người dùng nói rõ
    b.add_conditional_edges("confirm_execution", route_after_confirm)
    b.add_edge("dispatch_vla", "report")
    b.add_edge("report", END)

    return b.compile(
        checkpointer=InMemorySaver(),
        interrupt_before=["request_clarification", "confirm_execution"],
    )