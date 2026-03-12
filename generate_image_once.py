import base64
import os
from pathlib import Path

import requests


def main() -> None:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("Defina OPENROUTER_API_KEY no ambiente.")

    url = "https://openrouter.ai/api/v1/chat/completions"
    prompt = (
        "Cinematic wide shot, Alice falling slowly down a deep fantastical rabbit hole, "
        "walls lined with bookshelves and antique cupboards, floating orange marmalade jars, "
        "intricate wood textures, maps pinned to dirt walls, golden volumetric lighting from above, "
        "hyper-realistic, 8k, sharp focus, octane render, deep shadows, epic scale. "
        "Size 1024x1024. Quality high."
    )

    payload = {
        "model": "openai/gpt-5-image-mini",
        "modalities": ["image", "text"],
        "messages": [{"role": "user", "content": prompt}],
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    response = requests.post(url, headers=headers, json=payload, timeout=300)
    response.raise_for_status()

    data = response.json()
    message = data.get("choices", [{}])[0].get("message", {})
    images = message.get("images") or []
    if not images:
        raise RuntimeError("Nenhuma imagem retornada pelo modelo.")

    image_url_field = images[0].get("image_url", "")
    if isinstance(image_url_field, dict):
        image_url = image_url_field.get("url") or image_url_field.get("data") or ""
    else:
        image_url = image_url_field

    if isinstance(image_url, str) and image_url.startswith("data:image"):
        encoded = image_url.split(",", 1)[1]
    elif isinstance(image_url_field, dict) and image_url_field.get("b64_json"):
        encoded = image_url_field["b64_json"]
    else:
        raise RuntimeError("Formato de imagem inesperado.")

    image_bytes = base64.b64decode(encoded)

    out_path = Path("alice_rabbit_hole_1024_high.png")
    out_path.write_bytes(image_bytes)

    print(f"SAVED {out_path.as_posix()}")
    print(f"COST {data.get('usage', {}).get('cost')}")


if __name__ == "__main__":
    main()
