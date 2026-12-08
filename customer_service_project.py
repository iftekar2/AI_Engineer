from dotenv import load_dotenv
from anthropic import Anthropic
from pydantic import BaseModel, Field, field_validator, ValidationError
from typing import Literal
import anthropic

load_dotenv()
client = Anthropic()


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
    """Clean, user-safe error raised when triage fails after retrying."""


def customer_complaint_classifier(ticket: Ticket) -> Triage:
    last_problem = ""

    for attempt in range(2):
        try:
            response = client.messages.parse(
                model="claude-haiku-5-5",
                max_tokens=1000,
                system="You are a customer service agent who is good at classifying customer complaints. Classify the complaint by category and urgency, and write a draft reply. low: minor issue, little impact on the user; respond within 24h+. Medium: important to the user; respond within 8h. High: user is blocked, losing money, or at risk; respond within 1h.",
                messages=[{"role": "user", "content": ticket.text}],
                output_format=Triage,
            )
        except (ValidationError, anthropic.APIError) as e:
            last_problem = f"{type(e).__name__}: {e}"
            continue

        if response.stop_reason == "refusal":
            last_problem = "model refused"
            continue
        if response.stop_reason == "max_tokens":
            last_problem = "response cut off at max_tokens"
            continue
        if response.parsed_output is None:
            last_problem = "parsed_output was None"
            continue

        return response.parsed_output

    print(f"[debug] triage failed after 2 attempts: {last_problem}")
    raise TriageError("Sorry, we couldn't process this ticket automatically. A human agent will review it.")


def stream_customer_complaint_classifier(ticket: Ticket):
    for attempt in range(2): 
        full_text = ""

        try: 
            with client.messages.stream(
                model="claude-haiku-5-5",
                max_tokens=1000,
                system="You are a customer service agent who is good at classifying customer complaints. Classify the complaint by category and urgency, and write a draft reply.",
                messages=[{"role": "user", "content": ticket.text}],
                output_format=Triage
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
    try:
        ticket = Ticket(text="Hi, I was charged twice for my subscription this month and nobody has replied to my email.")
        result = customer_complaint_classifier(ticket)
    except ValidationError as e:
        print("Invalid ticket:", e.errors()[0]["msg"])
    except TriageError as e:
        print(e)
    else:
        print("Category:", result.category)
        print("Urgency: ", result.urgency)
        print("Reply:   ", result.draft_reply)