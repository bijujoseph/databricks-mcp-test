import os
import random
from typing import Literal

from pydantic import BaseModel
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
from databricks_langchain import ChatDatabricks

@tool
def get_quote_of_the_day() -> dict:
    """Returns a random inspirational quote of the day."""
    quotes = [
        {"author": "Steve Jobs", "quote": "The only way to do great work is to love what you do."},
        {"author": "Albert Einstein", "quote": "Life is like riding a bicycle. To keep your balance, you must keep moving."},
        {"author": "Maya Angelou", "quote": "You will face many defeats in life, but never let yourself be defeated."},
    ]
    return random.choice(quotes)

class ResponseFormat(BaseModel):
    status: Literal["input_required", "completed", "error"] = "completed"
    message: str = ""

def _setup_llm() -> ChatDatabricks:
    endpoint = os.getenv("DBX_LLM_ENDPOINT")
    if not endpoint:
        raise RuntimeError("Missing required env var: DBX_LLM_ENDPOINT")

    return ChatDatabricks(
        endpoint=endpoint,
        temperature=0.0,
        max_tokens=256,
        disable_streaming="tool_calling",
    )


class QuoteAgent:
    SUPPORTED_CONTENT_TYPES = ["text/plain"]

    SYSTEM_INSTRUCTION = (
        "You are a specialized assistant for quote-of-the-day requests. "
        "Use the 'get_quote_of_the_day' tool when the user asks for a quote, "
        "an inspirational message, or a quote of the day. "
        "If asked about anything else, politely refuse. "
        "Return the final user-facing answer in the structured response."
    )

    def __init__(self):
        llm = _setup_llm()
        tools = [get_quote_of_the_day]

        self.graph = create_react_agent(
            llm.bind_tools(tools),
            tools=tools,
            prompt=self.SYSTEM_INSTRUCTION,
            response_format=(
                "Always return JSON matching ResponseFormat. Set status to input_required, completed, or error as appropriate.",
                ResponseFormat,
            ),
        )