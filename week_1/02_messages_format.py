from dotenv import load_dotenv
import os
from anthropic import Anthropic

load_dotenv()
client = Anthropic()

def translate(word: str, language: str):
    message = client.messages.create(
        model = "claude-haiku-5-5",
        max_tokens=100, 
        messages=[
            {
                "role": "user", 
                "content": f"Translate {word} to {language}. Only output one word nothing else."
            }
        ]
    )

    return message.content[0].text

def chatbot(): 
    chat_history = []

    while True: 
        user_input = input("User: ")

        if user_input.lower() == "quit": 
            print("Conversation ended")
            break

        chat_history.append(
            {
                "role": "user", 
                "content": user_input
            }
        )

        response = client.messages.create(
            model = "claude-haiku-5-5",
            max_tokens=500, 
            messages=chat_history
        )
            
        assistant_response = response.content[0].text
        print(f"Assistant: {assistant_response}")
        chat_history.append(
            {
                "role": "assistant", 
                "content": assistant_response
            }
        )


if __name__ == "__main__":
    chatbot()