from dotenv import load_dotenv
from anthropic import Anthropic
import base64

load_dotenv()
client = Anthropic()


with open("/Users/iftekarhossain/Documents/AI_Engineering/week_1/uh_oh.png", "rb") as image_file:
    binary_data = image_file.read()
    base_64_encoded_data = base64.b64encode(binary_data)
    base64_string = base_64_encoded_data.decode('utf-8')

def send_image_to_claude(base64_string): 
    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64", 
                        "media_type": "image/png", 
                        "data": base64_string
                    }
                },{
                    "type": "text", 
                    "text": "What could have this person have done?"
                }
            ]
        }
    ]

    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=1000,
        messages=messages
    )

    for block in response.content:
        if block.type == "text":
            print(block.text)

if __name__ == "__main__": 
    send_image_to_claude(base64_string)