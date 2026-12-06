from dotenv import load_dotenv
from anthropic import Anthropic
import base64
import mimetypes
import httpx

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
                    "text": "What are these animals?"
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


def create_image_message(image_path): 
    with open(image_path, "rb") as image_file: 
        binary_data = image_file.read()

    base_64_encoded_data = base64.b64encode(binary_data)
    base64_string = base_64_encoded_data.decode("utf-8")
    mime_type, _ = mimetypes.guess_type(image_path)

    image_block = {
        "type": "image", 
        "source": {
            "type": "base64", 
            "media_type": mime_type,
            "data": base64_string
        }
    } 

    return image_block

def sending_multiple_images(): 
    messages = [
        {
            "role": "user", 
            "content": [
                create_image_message("/Users/iftekarhossain/Documents/AI_Engineering/week_1/animal1.png"), 
                create_image_message("/Users/iftekarhossain/Documents/AI_Engineering/week_1/animal2.png"),
                create_image_message("/Users/iftekarhossain/Documents/AI_Engineering/week_1/animal3.png"),
                {
                    "type": "text", 
                    "text": "Where can I find this animal?"
                }
            ], 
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


def read_image_from_url(): 
    image_url = "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQciumqsZ-hm_Y2w7dAdEskFuWq-_sZ0_Eu-weqPFmi0g&s=10"
    image_media_type = "image/jpeg"
    image_data = base64.b64encode(httpx.get(image_url).content).decode('utf-8')

    messages = [
        {
            "role": "user", 
            "content": [
                {
                    "type": "image", 
                    "source": {
                        "type": "base64", 
                        "media_type": image_media_type, 
                        "data": image_data 
                    }
                }, {
                    "type": "text", 
                    "text": "Describe this image"
                }
            ]
        }
    ]

    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=500, 
        messages=messages
    )

    for block in response.content: 
        if block.type == "text": 
            print(block.text)


def counting_number_of_people_in_image(): 
    message = [
        {
            "role": "user", 
            "content": [ create_image_message("/Users/iftekarhossain/Documents/AI_Engineering/week_1/image.png"),
                {
                    "type": "text", 
                    "text": "You have perfect vision and pay great attention to detail which makes you an expert at counting objects in images. How many people are in this picture? Some of the people may be partially obscured or cut off in the image or may only have an arm visible. Please count people even if you can only see a single body part. Before providing the answer, think step by step and analyze every part of the image."
                }
            ]
        }
    ]

    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=2000,
        messages=message
    )

    print("stop_reason:", response.stop_reason)
    for block in response.content:
        if block.type == "text":
            print(block.text)



if __name__ == "__main__": 
    counting_number_of_people_in_image()