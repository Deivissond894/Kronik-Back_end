import base64
import json
import os
from datetime import datetime

import requests


API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "openai/gpt-5-image-mini"
PROMPT = (
    "Cinematic wide shot, Alice falling slowly down a deep fantastical rabbit hole, "
    "walls lined with bookshelves and antique cupboards, floating orange marmalade jars, "
    "intricate wood textures, maps pinned to dirt walls, golden volumetric lighting from above, "
    "hyper-realistic, 8k, sharp focus, octane render, deep shadows, epic scale."
)


def extract_base64_image(response_json: dict) -> str:
    message = response_json.get("choices", [{}])[0].get("message", {})

    images = message.get("images") or []
    if images:
        image_url = images[0].get("image_url") or ""
        if image_url.startswith("data:image") and "," in image_url:
            return image_url.split(",", 1)[1]

    content = message.get("content")
    if isinstance(content, list):
        for item in content:
            image_url = item.get("image_url") or item.get("url") or ""
            if isinstance(image_url, str) and image_url.startswith("data:image") and "," in image_url:
                return image_url.split(",", 1)[1]

    raise RuntimeError("Resposta nao trouxe imagem em base64.")


def main() -> None:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("Defina OPENROUTER_API_KEY antes de executar.")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": MODEL,
        "modalities": ["text", "image"],
        "messages": [
            {
                "role": "user",
                "content": PROMPT,
            }
        ],
        "size": "1024x1024",
        "quality": "high",
    }

    response = requests.post(API_URL, headers=headers, json=payload, timeout=180)
    response.raise_for_status()
    data = response.json()

    img_b64 = extract_base64_image(data)
    img_bytes = base64.b64decode(img_b64)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_name = f"alice_rabbithole_high_{ts}.png"
    with open(out_name, "wb") as f:
        f.write(img_bytes)

    print(json.dumps({"file": out_name, "bytes": len(img_bytes)}))


if __name__ == "__main__":
    main()
