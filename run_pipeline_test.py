import json
from pathlib import Path

import requests


def main() -> None:
    text = Path("manual_test_input.txt").read_text(encoding="utf-8")

    payload = {
        "text": text,
        "summary_format": "One short cinematic paragraph in English with subject, environment, lighting, mood, and framing.",
        "size": "1024x1024",
        "quality": "high",
    }

    res = requests.post(
        "http://127.0.0.1:8000/api/generate-image",
        json=payload,
        timeout=600,
    )

    print(f"STATUS {res.status_code}")
    res.raise_for_status()

    data = res.json()
    summary = {
        "prompt_en": data.get("prompt_en", "")[:500],
        "mime_type": data.get("mime_type"),
        "image_base64_length": len(data.get("image_base64", "")),
        "usage": data.get("usage"),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
