from dotenv import load_dotenv
import os
from anthropic import Anthropic

load_dotenv()
client = Anthropic()

def generate_questions(topic, num_questions):
    message = client.messages.create(
        model = "claude-haiku-5-5",
        max_tokens= 500,
        system=f"You are an expert on {topic}. Generate thought-provoking questions about this topic. Always respond with a numbered list.",
        messages=[
            {"role": "user", "content": f"Generate {num_questions} thought-provoking questions about {topic}."}
        ],
        stop_sequences=[f"{num_questions + 1}"],
        stream=True
    )

    for event in message:
        if event.type == "content_block_delta":
            print(event.delta.text, flush=True, end="")

generate_questions("Free Will", 3)