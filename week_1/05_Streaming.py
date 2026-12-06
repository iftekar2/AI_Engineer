from anthropic import Anthropic
from dotenv import load_dotenv
import os

load_dotenv()
client = Anthropic()

def chat_with_claude():
    print("Welcome to Claude chatbot!")
    print("Type 'quite' to exit")

    messages = []

    while True: 
        user_input = input("You: ")

        if user_input.lower() == 'quit': 
            print("Goodbye!")
            break

        messages.append({"role": "user", "content": user_input})

        stream = client.messages.create(
            model = "claude-haiku-5-5",
            max_tokens= 500,
            messages = messages,
            stream = True
        )

        assistant = ""
        print("Claude: ", end="", flush=True)
        for event in stream: 
            if event.type == "content_block_delta":
                content = event.delta.text
                print(f"{content}", end="", flush=True)
                assistant += content

        print()
        messages.append({"role": "assistant", "content": assistant})

if __name__ == "__main__":
    chat_with_claude()