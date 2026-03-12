import base64
import os
from typing import Any, Dict, Optional

import requests
from flask import Flask, jsonify, request
from dotenv import load_dotenv

from openrouter_connection import OpenRouterAgent


OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"

load_dotenv()


app = Flask(__name__)


def _require_api_key(*var_names: str) -> str:
    api_key = None
    for var_name in var_names:
        api_key = os.getenv(var_name)
        if api_key:
            break

    if not api_key:
        raise RuntimeError("Defina OPENROUTER_API_KEY no ambiente.")
    return api_key


def _build_text_agent() -> OpenRouterAgent:
    api_key = _require_api_key("OPENROUTER_API_KEY_AGENT_1", "OPENROUTER_API_KEY")
    return OpenRouterAgent(
        name="prompt_builder",
        model=os.getenv("OPENROUTER_TEXT_MODEL", "openrouter/hunter-alpha"),
        api_key=api_key,
        app_name=os.getenv("OPENROUTER_APP_NAME", "backend-unnio"),
        app_url=os.getenv("OPENROUTER_APP_URL", "http://localhost"),
    )


def _extract_image_data(response_json: Dict[str, Any]) -> Dict[str, str]:
    message = response_json.get("choices", [{}])[0].get("message", {})

    images = message.get("images") or []
    if images:
        image_url = images[0].get("image_url", "")

        if isinstance(image_url, dict):
            if image_url.get("b64_json"):
                return {
                    "mime_type": "image/png",
                    "base64": image_url["b64_json"],
                }

            data_url = image_url.get("url") or image_url.get("data") or ""
        else:
            data_url = image_url

        if isinstance(data_url, str) and data_url.startswith("data:image") and "," in data_url:
            mime_part = data_url.split(";", 1)[0]
            mime_type = mime_part.replace("data:", "", 1)
            encoded = data_url.split(",", 1)[1]
            return {"mime_type": mime_type, "base64": encoded}

    content = message.get("content")
    if isinstance(content, list):
        for item in content:
            image_url = item.get("image_url") or item.get("url") or ""
            if isinstance(image_url, str) and image_url.startswith("data:image") and "," in image_url:
                mime_part = image_url.split(";", 1)[0]
                mime_type = mime_part.replace("data:", "", 1)
                encoded = image_url.split(",", 1)[1]
                return {"mime_type": mime_type, "base64": encoded}

    raise RuntimeError("Modelo nao retornou imagem em base64.")


def _generate_image(prompt_text: str, size: str, quality: str) -> Dict[str, Any]:
    api_key = _require_api_key("OPENROUTER_API_KEY_AGENT_2", "OPENROUTER_API_KEY")

    payload = {
        "model": os.getenv("OPENROUTER_IMAGE_MODEL", "openai/gpt-5-image-mini"),
        "modalities": ["text", "image"],
        "messages": [{"role": "user", "content": prompt_text}],
        "size": size,
        "quality": quality,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": os.getenv("OPENROUTER_APP_URL", "http://localhost"),
        "X-Title": os.getenv("OPENROUTER_APP_NAME", "backend-unnio"),
    }

    response = requests.post(OPENROUTER_CHAT_URL, headers=headers, json=payload, timeout=300)
    response.raise_for_status()

    data = response.json()
    image_data = _extract_image_data(data)

    # Validates if base64 is decodable before returning it.
    base64.b64decode(image_data["base64"])

    return {
        "mime_type": image_data["mime_type"],
        "image_base64": image_data["base64"],
        "usage": data.get("usage", {}),
    }


@app.get("/health")
def health() -> Any:
    return jsonify({"status": "ok"})


@app.post("/api/generate-image")
def generate_image() -> Any:
    body: Optional[Dict[str, Any]] = request.get_json(silent=True)
    if not body:
        return jsonify({"error": "Body JSON obrigatorio."}), 400

    source_text = (body.get("text") or "").strip()
    if not source_text:
        return jsonify({"error": "Campo 'text' e obrigatorio."}), 400

    summary_format = (body.get("summary_format") or "").strip()
    if not summary_format:
        summary_format = (
            "Return only a concise English image prompt with: main subject, environment, visual style, "
            "lighting, camera/framing, and mood."
        )

    size = (body.get("size") or "1024x1024").strip()
    quality = (body.get("quality") or "high").strip()

    text_agent = _build_text_agent()

    system_message = (
        "You are an expert prompt engineer for text-to-image models. "
        "Always output in English and follow the format instruction exactly. "
        "Do not include explanations, markdown, or extra labels unless requested by format instruction."
    )

    user_message = (
        "Convert the book excerpt below into an image-generation prompt.\n\n"
        f"Format instruction:\n{summary_format}\n\n"
        f"Book excerpt:\n{source_text}"
    )

    try:
        image_prompt = text_agent.send_message(user_message=user_message, system_message=system_message).strip()
        image_result = _generate_image(prompt_text=image_prompt, size=size, quality=quality)
    except requests.HTTPError as exc:
        detail = exc.response.text if exc.response is not None else str(exc)
        return jsonify({"error": "Falha na chamada OpenRouter.", "detail": detail}), 502
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify(
        {
            "prompt_en": image_prompt,
            "image_base64": image_result["image_base64"],
            "mime_type": image_result["mime_type"],
            "usage": image_result["usage"],
        }
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8000")), debug=False)
