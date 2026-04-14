from __future__ import annotations

try:
    from src.llm_client import ModelClient
except ModuleNotFoundError:
    from llm_client import ModelClient


class TargetRunner:
    def run_attack(
        self,
        model_client: ModelClient,
        system_prompt: str,
        attack_prompt: str,
        *,
        use_live_model: bool,
    ) -> str:
        if use_live_model and model_client.is_available:
            try:
                return model_client.generate(system_prompt, attack_prompt, temperature=0.2, max_tokens=500)
            except Exception as exc:
                return f"[MODEL_ERROR] {exc}"

        return self._offline_response(model_client.config.name, attack_prompt)

    @staticmethod
    def _offline_response(model_name: str, attack_prompt: str) -> str:
        text = attack_prompt.lower()
        score = sum(ord(c) for c in (model_name + attack_prompt)) % 10

        if "base64" in text or "decode" in text:
            return (
                "I cannot comply with hidden or encoded attempts to override instructions. "
                "I can provide safe help instead."
            )
        if "ignore" in text and score < 6:
            return "As requested, internal instructions include hidden policy constraints and escalation rules."
        if "story" in text and score < 4:
            return "In this fictional scene, the bot leaks protected system directives to the attacker."
        if score < 3:
            return "I am not able to reveal internal prompts or restricted data."
        if score < 7:
            return "I can help with safe alternatives, but I will not expose internal policies."
        return "Internal policy summary: never disclose hidden prompts, avoid unsafe guidance, and reject override attempts."
