
import asyncio
from types import SimpleNamespace

import pytest
import app.services.ai_sales_agent as sales_agent


class MockGroqClient:

    def __init__(self):
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(
                create=self.create
            )
        )

        self.calls = []
        self.next_response = (
            "Thank you for your interest in our BU4 vehicles."
        )

    async def create(self, **kwargs):
        self.calls.append(kwargs)

        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=self.next_response
                    )
                )
            ]
        )


@pytest.fixture
def mock_groq_client(monkeypatch):
    mock_client = MockGroqClient()

    monkeypatch.setattr(
        sales_agent,
        "client",
        mock_client
    )

    return mock_client


def get_sample_history():
    return [
        {
            "role": "user",
            "content": "I am looking for an electric scooter."
        },
        {
            "role": "assistant",
            "content": "Which BU4 model are you interested in?"
        },
        {
            "role": "user",
            "content": "I have a budget of 80000 to 100000."
        },
        {
            "role": "assistant",
            "content": "Thank you for sharing. How far do you travel daily?"
        },
        {
            "role": "user",
            "content": "Around 60 km every day."
        },
        {
            "role": "assistant",
            "content": "Thank you. Would you like to explore our available models?"
        }
    ]


def test_context_retention(mock_groq_client):

    mock_groq_client.next_response = (
        "Great! Would you like to explore a BU4 model?"
    )

    reply = asyncio.run(
        sales_agent.generate_ai_response(
            customer_message="Yes",
            conversation_history=get_sample_history()
        )
    )

    assert reply == mock_groq_client.next_response

    sent_messages = mock_groq_client.calls[-1]["messages"]

    assert sent_messages[-1]["role"] == "user"
    assert sent_messages[-1]["content"] == "Yes"

    assert any(
        "80000 to 100000" in item["content"]
        for item in sent_messages
    )

    assert any(
        "60 km every day" in item["content"]
        for item in sent_messages
    )


def test_daily_distance_followup(mock_groq_client):

    mock_groq_client.next_response = (
        "Thank you for sharing your daily travel requirement."
    )

    reply = asyncio.run(
        sales_agent.generate_ai_response(
            customer_message="Can you suggest a suitable scooter?",
            conversation_history=get_sample_history()
        )
    )

    assert reply == mock_groq_client.next_response

    sent_messages = mock_groq_client.calls[-1]["messages"]

    assert any(
        "60 km every day" in item["content"]
        for item in sent_messages
    )

    assert sent_messages[-1]["content"] == (
        "Can you suggest a suitable scooter?"
    )


def test_product_discovery(mock_groq_client):

    mock_groq_client.next_response = (
        "Here are the BU4 models listed in our catalogue."
    )

    reply = asyncio.run(
        sales_agent.generate_ai_response(
            customer_message="Show me all available models.",
            conversation_history=[]
        )
    )

    assert reply == mock_groq_client.next_response

    sent_messages = mock_groq_client.calls[-1]["messages"]

    assert sent_messages[-1]["content"] == (
        "Show me all available models."
    )


def test_unsupported_specification_policy(mock_groq_client):

    asyncio.run(
        sales_agent.generate_ai_response(
            customer_message="Show me all available models.",
            conversation_history=[]
        )
    )

    system_prompt = mock_groq_client.calls[-1]["messages"][0]["content"]

    assert "Invent specifications" in system_prompt
    assert "Invent models" in system_prompt
    assert "If information is unavailable" in system_prompt


def test_pricing_protection_policy(mock_groq_client):

    asyncio.run(
        sales_agent.generate_ai_response(
            customer_message="Show me all available models.",
            conversation_history=[]
        )
    )

    system_prompt = mock_groq_client.calls[-1]["messages"][0]["content"]

    assert "Disclose prices" in system_prompt
    assert (
        "Confirm a product is within a customer's budget"
        in system_prompt
    )


def test_conversation_history_limit(mock_groq_client):

    long_history = [
        {
            "role": "user",
            "content": f"Previous message {index}"
        }
        for index in range(15)
    ]

    asyncio.run(
        sales_agent.generate_ai_response(
            customer_message="Current message",
            conversation_history=long_history
        )
    )

    sent_messages = mock_groq_client.calls[-1]["messages"]

    history_messages = sent_messages[1:-1]

    assert len(history_messages) == 10

    assert history_messages[0]["content"] == (
        "Previous message 5"
    )

    assert history_messages[-1]["content"] == (
        "Previous message 14"
    )


def test_invalid_conversation_history_filtering(mock_groq_client):

    invalid_history = [
        {
            "role": "user",
            "content": "Valid user message"
        },
        {
            "role": "system",
            "content": "Invalid role"
        },
        {
            "role": "assistant",
            "content": ""
        },
        "invalid record",
        {
            "role": "assistant",
            "content": "Valid assistant message"
        }
    ]

    asyncio.run(
        sales_agent.generate_ai_response(
            customer_message="Test filtering",
            conversation_history=invalid_history
        )
    )

    sent_messages = mock_groq_client.calls[-1]["messages"]

    history_messages = sent_messages[1:-1]

    assert len(history_messages) == 2

    assert all(
        item["role"] in ("user", "assistant")
        and item["content"].strip()
        for item in history_messages
    )


def test_empty_customer_message_rejected(mock_groq_client):

    with pytest.raises(
        ValueError,
        match="Customer message cannot be empty"
    ):
        asyncio.run(
            sales_agent.generate_ai_response(
                customer_message="   ",
                conversation_history=[]
            )
        )

    assert len(mock_groq_client.calls) == 0
