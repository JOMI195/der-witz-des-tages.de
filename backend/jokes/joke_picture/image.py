import base64
import os

import requests


class ImageGenerationError(Exception):
    pass


class TransientImageGenerationError(ImageGenerationError):
    pass


def generate_image_content(promptContent: str) -> bytes:
    API_KEY = os.environ.get("GETIMGAI_API_KEY")

    base_url = "https://api.getimg.ai/v1"

    generation_endpoint = "/essential-v2/text-to-image"

    headers = {
        "accept": "application/json",
        "authorization": f"Bearer {API_KEY}",
        "content-Type": "application/json",
    }

    generation_data = {
        "prompt": f"{promptContent}",
        "style": "art",
        "aspect_ratio": "1:1",
        "response_format": "b64",
        "output_format": "jpeg",
    }

    response_generation = requests.post(
        f"{base_url}{generation_endpoint}",
        headers=headers,
        json=generation_data,
        timeout=120,
    )

    if response_generation.status_code == 200:
        generated_data = response_generation.json()
        generated_image_data = base64.b64decode(generated_data["image"])
        return generated_image_data

    status = response_generation.status_code
    error = (
        TransientImageGenerationError
        if status == 429 or status >= 500
        else ImageGenerationError
    )
    raise error(
        f"Error generating image: {status} "
        f"(request-id {response_generation.headers.get('request-id')}): "
        f"{response_generation.text[:500]}"
    )
