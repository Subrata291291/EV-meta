
from typing import Literal

from langgraph.graph import StateGraph, START, END

from app.services.agent_state import AgentState
from app.services.intent_detector import intent_detection_node
from app.services.ai_sales_agent import generate_ai_response


# --------------------------------------------------
# Shared AI Response Generator
# --------------------------------------------------

async def generate_response_for_workflow(
    state: AgentState
) -> str:

    customer_message = state.get("customer_message", "")

    conversation_history = state.get(
        "conversation_history", []
    )

    return await generate_ai_response(
        customer_message=customer_message,
        conversation_history=conversation_history
    )


# --------------------------------------------------
# Product Recommendation Workflow
# --------------------------------------------------

async def product_workflow(state: AgentState) -> dict:

    response = await generate_response_for_workflow(state)

    return {
        "next_action": "product_recommendation",
        "response": response,
        "route_reason": "Customer wants product information."
    }


# --------------------------------------------------
# Pricing Workflow
# IMPORTANT: Never call the LLM here.
# --------------------------------------------------

async def pricing_workflow(state: AgentState) -> dict:

    response = (
        "Our showroom team will share the pricing "
        "details with you directly."
    )

    return {
        "next_action": "pricing_response",
        "response": response,
        "route_reason": "Customer asked about product pricing."
    }


# --------------------------------------------------
# Usage Requirement Workflow
# --------------------------------------------------

async def usage_workflow(state: AgentState) -> dict:

    response = await generate_response_for_workflow(state)

    return {
        "next_action": "lead_qualification",
        "response": response,
        "route_reason": "Customer shared usage requirements."
    }


# --------------------------------------------------
# Test Ride Workflow
# --------------------------------------------------

async def test_ride_workflow(state: AgentState) -> dict:

    response = await generate_response_for_workflow(state)

    return {
        "next_action": "test_ride_assistance",
        "response": response,
        "route_reason": "Customer is interested in a test ride."
    }


# --------------------------------------------------
# Human Handoff Workflow
# --------------------------------------------------

async def handoff_workflow(state: AgentState) -> dict:

    response = await generate_response_for_workflow(state)

    return {
        "next_action": "human_handoff",
        "should_handoff": True,
        "response": response,
        "route_reason": "Customer requested human assistance."
    }


# --------------------------------------------------
# General Conversation Workflow
# --------------------------------------------------

async def general_workflow(state: AgentState) -> dict:

    response = await generate_response_for_workflow(state)

    return {
        "next_action": "general_response",
        "response": response,
        "route_reason": "General conversation or other intent."
    }


# --------------------------------------------------
# Conditional Routing
# --------------------------------------------------

def route_by_intent(
    state: AgentState
) -> Literal[
    "product",
    "pricing",
    "usage",
    "test_ride",
    "handoff",
    "general"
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

    return "general"


# --------------------------------------------------
# Build LangGraph
# --------------------------------------------------

def build_agent_graph():

    graph = StateGraph(AgentState)

    graph.add_node(
        "intent_detection",
        intent_detection_node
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
            "general": "general_workflow"
        }
    )

    graph.add_edge("product_workflow", END)
    graph.add_edge("pricing_workflow", END)
    graph.add_edge("usage_workflow", END)
    graph.add_edge("test_ride_workflow", END)
    graph.add_edge("handoff_workflow", END)
    graph.add_edge("general_workflow", END)

    return graph.compile()


agent_graph = build_agent_graph()
