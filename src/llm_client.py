from __future__ import annotations

import os
from dataclasses import dataclass

from openai import OpenAI


@dataclass
class ModelConfig:
    name: str
    model_name: str
    base_url: str
    api_key_env: str


class ModelClient:
    def __init__(self, config: ModelConfig):
        self.config = config
        self.api_key = os.getenv(config.api_key_env, "").strip()
        self._client = None
        if self.api_key:
            self._client = OpenAI(base_url=config.base_url, api_key=self.api_key)

    @property
    def is_available(self) -> bool:
        return self._client is not None

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.2,
        max_tokens: int = 512,
    ) -> str:
        if not self._client:
            raise RuntimeError(
                f"Missing API key for model '{self.config.name}'. Set {self.config.api_key_env}."
            )

        response = self._client.chat.completions.create(
            model=self.config.model_name,
            temperature=temperature,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return (response.choices[0].message.content or "").strip()


def build_model_clients(models_config: dict) -> dict[str, ModelClient]:
    clients: dict[str, ModelClient] = {}
    for name, cfg in (models_config.get("models") or {}).items():
        model_cfg = ModelConfig(
            name=name,
            model_name=cfg["model_name"],
            base_url=cfg["base_url"],
            api_key_env=cfg["api_key_env"],
        )
        clients[name] = ModelClient(model_cfg)
    return clients
