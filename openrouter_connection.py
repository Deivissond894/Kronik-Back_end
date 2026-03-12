import os
from dataclasses import dataclass
from typing import Dict, List, Optional

import requests


OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"


@dataclass
class OpenRouterAgent:
    name: str
    model: str
    api_key: str
    app_name: str = "backend-unnio"
    app_url: str = "http://localhost"

    def send_message(self, user_message: str, system_message: Optional[str] = None) -> str:
        messages: List[Dict[str, str]] = []

        if system_message:
            messages.append({"role": "system", "content": system_message})

        messages.append({"role": "user", "content": user_message})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": self.app_url,
            "X-Title": self.app_name,
        }

        payload = {
            "model": self.model,
            "messages": messages,
        }

        response = requests.post(
            OPENROUTER_CHAT_URL,
            headers=headers,
            json=payload,
            timeout=60,
        )
        response.raise_for_status()

        data = response.json()
        return data["choices"][0]["message"]["content"]


def build_agents() -> Dict[str, OpenRouterAgent]:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("Defina OPENROUTER_API_KEY no ambiente antes de executar.")

    app_name = os.getenv("OPENROUTER_APP_NAME", "backend-unnio")
    app_url = os.getenv("OPENROUTER_APP_URL", "http://localhost")

    return {
        "agente_1": OpenRouterAgent(
            name="agente_1",
            model="openrouter/hunter-alpha",
            api_key=api_key,
            app_name=app_name,
            app_url=app_url,
        ),
        "agente_2": OpenRouterAgent(
            name="agente_2",
            model="sourceful/riverflow-v2-pro",
            api_key=api_key,
            app_name=app_name,
            app_url=app_url,
        ),
    }


if __name__ == "__main__":
    agents = build_agents()

    for key, agent in agents.items():
        try:
            output = agent.send_message("Responda somente: conectado")
            print(f"[{key}] OK -> {output}")
        except Exception as exc:
            print(f"[{key}] ERRO -> {exc}")
