import httpx
from ..core.config import get_settings


class LLMClient:
    """OpenAI-uyumlu v1 ucu istemcisi.

    Not: Sonuçlar kesin tespit değildir; yalnızca risk göstergesidir.
    """

    def __init__(self):
        self.settings = get_settings()

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.llm_base_url and self.settings.llm_model)

    async def chat(self, messages: list[dict], temperature: float = 0.2) -> str:
        s = self.settings
        url = s.llm_base_url.rstrip("/") + "/chat/completions"
        headers = {"Content-Type": "application/json"}
        if s.llm_api_key:
            headers["Authorization"] = f"Bearer {s.llm_api_key}"
        payload = {"model": s.llm_model, "messages": messages, "temperature": temperature}
        async with httpx.AsyncClient(timeout=s.llm_timeout) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
        msg = data["choices"][0]["message"]
        # Reasoning modelleri bazen content boş, reasoning_content dolu döner
        return msg.get("content") or msg.get("reasoning_content") or ""
