"""
Milestone 3: ask Claude a question using retrieved chunks as context.

Flow (see POST /ask in main.py):
  question -> embed -> pgvector top-k chunks -> prompt Claude with the chunks
  -> answer that cites chunks as [1], [2], ...

The API key is read from ANTHROPIC_API_KEY (backend/.env). The model can be
changed with ANTHROPIC_MODEL; Haiku 4.5 is cheap and fine for this task.
"""

import os

import anthropic
from dotenv import load_dotenv

load_dotenv()

MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5-20251001")
MAX_OUTPUT_TOKENS = 600

# Rough prices in USD per million tokens, used only for the cost estimate we
# return. Update if you change models or prices change.
INPUT_PRICE_PER_M = 1.0
OUTPUT_PRICE_PER_M = 5.0

SYSTEM_PROMPT = (
    "You answer questions using ONLY the numbered context passages provided. "
    "Cite the passages you used with bracketed numbers like [1] or [2][3]. "
    "Write plain text only: no markdown, no asterisks, no bullet symbols. "
    "If the passages do not contain the answer, reply only with: "
    "'I could not find this in the uploaded documents.' Do not describe or "
    "summarize the passages and do not guess. Be concise."
)


class QAError(Exception):
    """An error with a message that is safe to show to the user."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def build_context(chunks: list) -> str:
    parts = []
    for i, c in enumerate(chunks, start=1):
        parts.append(f"[{i}] (source: {c['filename']}, chunk {c['chunk_index']})\n{c['text']}")
    return "\n\n".join(parts)


def ask_claude(question: str, chunks: list) -> dict:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise QAError(500, "ANTHROPIC_API_KEY is not set. Add it to backend/.env and restart.")

    client = anthropic.Anthropic()
    user_message = f"Context passages:\n\n{build_context(chunks)}\n\nQuestion: {question}"

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_OUTPUT_TOKENS,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
    except anthropic.AuthenticationError:
        raise QAError(401, "The Anthropic API key was rejected. Check ANTHROPIC_API_KEY in backend/.env.")
    except anthropic.BadRequestError as e:
        # Out-of-credit shows up as a 400 with a message about the credit balance.
        if "credit balance" in str(e).lower():
            raise QAError(
                402,
                "API credit exhausted. Add more credit in the Claude Console "
                "(Billing) to keep asking questions.",
            )
        raise QAError(400, f"Claude rejected the request: {e}")
    except anthropic.RateLimitError:
        raise QAError(429, "Rate limit reached. Wait a moment and try again.")
    except anthropic.APIConnectionError:
        raise QAError(503, "Could not reach the Anthropic API. Check your internet connection.")
    except anthropic.APIStatusError as e:
        raise QAError(502, f"Anthropic API error ({e.status_code}).")

    answer = "".join(block.text for block in response.content if block.type == "text")
    in_tok = response.usage.input_tokens
    out_tok = response.usage.output_tokens
    cost = (in_tok * INPUT_PRICE_PER_M + out_tok * OUTPUT_PRICE_PER_M) / 1_000_000

    return {
        "answer": answer,
        "model": MODEL,
        "usage": {
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "estimated_cost_usd": round(cost, 5),
        },
    }
