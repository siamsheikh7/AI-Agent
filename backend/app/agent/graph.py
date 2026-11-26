
from langgraph.graph import StateGraph, START, END

from app.agent.state import CKDAgentState
from app.agent.nodes import (
    detect_intent,
    prediction_node,
    retrieval_node,
    response_node,
)


def route_after_intent(state: CKDAgentState) -> str:
    """Choose the workflow based on detected intent."""

    intent = state.get("intent")

    if intent in ("prediction", "mixed"):
        return "prediction"

    return "retrieval"


def route_after_prediction(state: CKDAgentState) -> str:
    """Continue to retrieval after prediction."""

    return "retrieval"


def build_agent():
    """Build and compile the CKD LangGraph workflow."""

    workflow = StateGraph(CKDAgentState)

    # Register nodes
    workflow.add_node("intent_detection", detect_intent)
    workflow.add_node("prediction", prediction_node)
    workflow.add_node("retrieval", retrieval_node)
    workflow.add_node("response", response_node)

    # Starting point
    workflow.add_edge(START, "intent_detection")

    # Conditional routing
    workflow.add_conditional_edges(
        "intent_detection",
        route_after_intent,
        {
            "prediction": "prediction",
            "retrieval": "retrieval",
        },
    )

    # Prediction -> Retrieval
    workflow.add_edge("prediction", "retrieval")

    # Retrieval -> LLM response
    workflow.add_edge("retrieval", "response")

    # End
    workflow.add_edge("response", END)

    return workflow.compile()


# Shared compiled agent
ckd_agent = build_agent()
