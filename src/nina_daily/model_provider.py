"""OpenAI-compatible chat completion provider."""
import os
from dataclasses import dataclass
from openai import OpenAI


@dataclass(frozen=True)
class ModelProfile:
    base_url: str
    api_key: str
    model: str
    family: str = "openai-compatible"


def load_profile() -> ModelProfile:
    return ModelProfile(
        os.environ.get("NINADAILY_BASE_URL", "https://api.deepseek.com").rstrip("/"),
        os.environ.get("NINADAILY_API_KEY", ""),
        os.environ.get("NINADAILY_MODEL", "deepseek-flash"),
    )


class NinaModelProvider:
    """Wraps a single model profile with OpenAI-compatible client.

    Uses the API key, base URL and exact model name from the selected
    profile. Single model only; errors surface directly.
    """

    def __init__(self, profile: ModelProfile) -> None:
        self.profile = profile
        self.client = OpenAI(
            api_key=profile.api_key,
            base_url=profile.base_url,
            max_retries=0,
        )

    def chat_completion(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.3,
        max_tokens: int = 256,
        enable_thinking: bool = False,
    ) -> str:
        """Send a chat completion request and return content text."""
        messages: list[dict] = []

        if system_prompt:
            msg: dict = {"role": "system", "content": system_prompt}
            # DashScope supports ephemeral cache_control on system messages
            if "dashscope" in self.profile.family.lower():
                msg = {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": system_prompt,
                            "cache_control": {"type": "ephemeral"},
                        }
                    ],
                }
            messages.append(msg)

        messages.append({"role": "user", "content": user_message})

        extra_body = {}
        if "dashscope" in self.profile.family.lower() and not enable_thinking:
            extra_body["enable_thinking"] = False
        elif self.profile.base_url == "https://api.deepseek.com":
            extra_body["thinking"] = {
                "type": "enabled" if enable_thinking else "disabled"
            }

        response = self.client.chat.completions.create(
            model=self.profile.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            extra_body=extra_body,
        )

        content = response.choices[0].message.content or ""
        return content.strip()
