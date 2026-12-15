import json
from pathlib import Path
from typing import Literal

import anthropic
from anthropic import Anthropic
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError, field_validator

from tools import TOOLS, init_db, run_tool

load_dotenv()
client = Anthropic()
init_db()

MODEL_NAME = "claude-haiku-5-5"
MAX_ITERATIONS = 8

SYSTEM_PROMPT = (
    "You are a customer service agent who is good at classifying customer complaints. "
    "Classify the complaint by category and urgency, and write a draft reply. "
    "low: minor issue, little impact on the user; respond within 24h+. "
    "Medium: important to the user; respond within 8h. "
    "High: user is blocked, losing money, or at risk; respond within 1h. "
    "When a ticket mentions an order, policy question, or issue requiring follow-up, "
    "use lookup_order to inspect order status, search_kb to verify company policy, "
    "and add_ticket_note to log an internal note for the support team before replying."
)


class Triage(BaseModel):
    category: Literal["billing", "technical", "subscription", "feedback", "other"]
    urgency: Literal["low", "medium", "high"]
    draft_reply: str


class Ticket(BaseModel):
    text: str = Field(min_length=1, max_length=5000)

    @field_validator("text")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Ticket can't be empty or just whitespace.")
        return v


class TriageError(Exception):
    """Clean, user-safe error raised when triage fails."""


TRIAGE_SCHEMA = anthropic.transform_schema(Triage)


def _serialize_messages(messages: list[dict]) -> list[dict]:
    """Convert SDK content blocks into JSON-serializable dicts for transcript files."""
    serialized = []
    for msg in messages:
        content = msg["content"]
        if isinstance(content, list):
            content = [
                block.model_dump() if hasattr(block, "model_dump") else block
                for block in content
            ]
        serialized.append({"role": msg["role"], "content": content})
    return serialized


def _save_transcript(
    transcript_path: str | Path | None,
    ticket_text: str,
    iterations: int,
    messages: list[dict],
    result: Triage | None = None,
    error: str | None = None,
) -> None:
    if transcript_path is None:
        return
    path = Path(transcript_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "model": MODEL_NAME,
        "ticket": ticket_text,
        "iterations": iterations,
        "final_triage": result.model_dump() if result else None,
        "error": error,
        "messages": _serialize_messages(messages),
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def customer_complaint_classifier(
    ticket: Ticket,
    transcript_path: str | Path | None = None,
) -> Triage:
    messages: list[dict] = [{"role": "user", "content": ticket.text}]

    for step in range(1, MAX_ITERATIONS + 1):
        try:
            response = client.messages.create(
                model=MODEL_NAME,
                max_tokens=1000,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                output_config={"format": {"type": "json_schema", "schema": TRIAGE_SCHEMA}},
                messages=messages,
            )
        except anthropic.APIError as e:
            err_msg = f"{type(e).__name__}: {e}"
            print(f"[debug] API failure on step {step}: {err_msg}")
            _save_transcript(transcript_path, ticket.text, step, messages, error=err_msg)
            raise TriageError(
                "Sorry, we couldn't process this ticket automatically. A human agent will review it."
            ) from e

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result_text, is_error = run_tool(block.name, block.input)
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result_text,
                            "is_error": is_error,
                        }
                    )
            messages.append({"role": "user", "content": tool_results})
            continue

        if response.stop_reason == "end_turn":
            text_blocks = [b.text for b in response.content if b.type == "text"]
            if not text_blocks:
                err_msg = "end_turn with no text block"
                _save_transcript(transcript_path, ticket.text, step, messages, error=err_msg)
                raise TriageError(
                    "Sorry, we couldn't process this ticket automatically. A human agent will review it."
                )
            try:
                triage = Triage.model_validate_json(text_blocks[-1])
            except ValidationError as e:
                err_msg = f"ValidationError: {e}"
                print(f"[debug] invalid structured output: {err_msg}")
                _save_transcript(transcript_path, ticket.text, step, messages, error=err_msg)
                raise TriageError(
                    "Sorry, we couldn't process this ticket automatically. A human agent will review it."
                ) from e

            _save_transcript(transcript_path, ticket.text, step, messages, result=triage)
            return triage

        err_msg = f"unexpected stop_reason={response.stop_reason}"
        print(f"[debug] triage stopped early: {err_msg}")
        _save_transcript(transcript_path, ticket.text, step, messages, error=err_msg)
        raise TriageError(
            "Sorry, we couldn't process this ticket automatically. A human agent will review it."
        )

    err_msg = f"exceeded MAX_ITERATIONS ({MAX_ITERATIONS})"
    print(f"[debug] {err_msg}")
    _save_transcript(transcript_path, ticket.text, MAX_ITERATIONS, messages, error=err_msg)
    raise TriageError(
        "Sorry, we couldn't process this ticket automatically. A human agent will review it."
    )


def stream_customer_complaint_classifier(ticket: Ticket):
    for attempt in range(2):
        full_text = ""

        try:
            with client.messages.stream(
                model=MODEL_NAME,
                max_tokens=1000,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": ticket.text}],
                output_format=Triage,
            ) as stream:
                for text in stream.text_stream:
                    full_text += text
                    yield text

            Triage.model_validate_json(full_text)
            return
        except (ValidationError, anthropic.APIError) as e:
            if attempt == 0:
                yield "\n[retrying...]\n"
                continue
            yield f"\n[error] Sorry, we couldn't process this ticket automatically: {type(e).__name__}"


if __name__ == "__main__":
    transcript_file = Path(__file__).resolve().parent / "transcripts" / "error_recovery.json"
    try:
        sample_ticket = Ticket(
            text="Hi, my order 1002 still hasn't shipped and my card shows a $149 hold! What is going on?"
        )
        result = customer_complaint_classifier(
            sample_ticket,
            transcript_path=transcript_file,
        )
    except ValidationError as e:
        print("Invalid ticket:", e.errors()[0]["msg"])
    except TriageError as e:
        print(e)
    else:
        print("Category:  ", result.category)
        print("Urgency:   ", result.urgency)
        print("Reply:     ", result.draft_reply)
        print("Transcript:", transcript_file)
