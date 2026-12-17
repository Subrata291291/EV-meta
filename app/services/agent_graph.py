
from typing import Literal

from langgraph.graph import StateGraph, START, END

from app.services.agent_state import AgentState
from app.services.intent_detector import intent_detection_node
from app.services.ai_sales_agent import generate_ai_response

async def generate_response_for_workflow(state: AgentState) -> str:

    deterministic_response = state.get("deterministic_response")

    if deterministic_response:
        return deterministic_response

    return await generate_ai_response(
        customer_message=state.get("customer_message", ""),
        conversation_history=state.get("conversation_history", []),
    )


# Product workflow
async def product_workflow(state: AgentState) -> dict:

    response = await generate_response_for_workflow(state)

    return {
        "next_action": "product_recommendation",
        "response": response,
        "route_reason": state.get(
            "route_reason",
            "Customer wants product information.",
        ),
    }


# Pricing workflow - never calls LLM
async def pricing_workflow(state: AgentState) -> dict:

    return {
        "next_action": "pricing_response",
        "response": (
            "Our showroom team will share the pricing "
            "details with you directly."
        ),
        "route_reason": "Customer asked about product pricing.",
    }


# Usage workflow
async def usage_workflow(state: AgentState) -> dict:

    response = await generate_response_for_workflow(state)

    return {
        "next_action": "lead_qualification",
        "response": response,
        "route_reason": state.get(
            "route_reason",
            "Customer shared usage requirements.",
        ),
    }


# Test ride workflow
async def test_ride_workflow(state: AgentState) -> dict:

    response = await generate_response_for_workflow(state)

    return {
        "next_action": "test_ride_assistance",
        "response": response,
        "route_reason": "Customer is interested in a test ride.",
    }


# Human handoff - no LLM required
async def handoff_workflow(state: AgentState) -> dict:

    return {
        "next_action": "human_handoff",
        "should_handoff": True,
        "response": (
            state.get("deterministic_response")
            or "Certainly! I'll connect you with our showroom team. "
            "They will assist you further."
        ),
        "route_reason": "Customer requested human assistance.",
    }


# General conversation
async def general_workflow(state: AgentState) -> dict:

    response = await generate_response_for_workflow(state)

    return {
        "next_action": "general_response",
        "response": response,
        "route_reason": "General conversation or other intent.",
    }


def route_by_intent(
    state: AgentState,
) -> Literal[
    "product",
    "pricing",
    "usage",
    "test_ride",
    "handoff",
    "general",
]:

    intent = state.get("intent", "other")

    if intent == "human_handoff" or state.get("should_handoff"):
        return "handoff"

    if intent == "product_inquiry":
        return "product"

    if intent == "pricing_inquiry":
        return "pricing"

    if intent == "usage_requirement":
        return "usage"

    if intent == "test_ride":
        return "test_ride"

    if intent == "purchase_intent":
        return "usage"

    return "general"


def build_agent_graph():

    graph = StateGraph(AgentState)

    graph.add_node(
        "intent_detection",
        intent_detection_node,
    )

    graph.add_node("product_workflow", product_workflow)
    graph.add_node("pricing_workflow", pricing_workflow)
    graph.add_node("usage_workflow", usage_workflow)
    graph.add_node("test_ride_workflow", test_ride_workflow)
    graph.add_node("handoff_workflow", handoff_workflow)
    graph.add_node("general_workflow", general_workflow)

    graph.add_edge(START, "intent_detection")

    graph.add_conditional_edges(
        "intent_detection",
        route_by_intent,
        {
            "product": "product_workflow",
            "pricing": "pricing_workflow",
            "usage": "usage_workflow",
            "test_ride": "test_ride_workflow",
            "handoff": "handoff_workflow",
            "general": "general_workflow",
        },
    )

    graph.add_edge("product_workflow", END)
    graph.add_edge("pricing_workflow", END)
    graph.add_edge("usage_workflow", END)
    graph.add_edge("test_ride_workflow", END)
    graph.add_edge("handoff_workflow", END)
    graph.add_edge("general_workflow", END)

    return graph.compile()


agent_graph = build_agent_graph()
