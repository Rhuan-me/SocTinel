import re
from typing import Type, TypeVar
import requests
import urllib3
from pydantic import BaseModel
from app.core.config import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OLLAMA_TIMEOUT,
    OLLAMA_VERIFY_SSL,
)

if not OLLAMA_VERIFY_SSL:
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

T = TypeVar("T", bound=BaseModel)


def _limpar_json_texto(texto: str) -> str:
    """Remove blocos <think>...</think> ou cercas markdown caso o modelo local os inclua."""
    limpo = re.sub(r"<think>.*?</think>", "", texto, flags=re.DOTALL).strip()
    if limpo.startswith("```"):
        limpo = re.sub(r"^```(?:json)?\s*|\s*```$", "", limpo, flags=re.DOTALL).strip()
    return limpo


def _descobrir_modelo_disponivel(base_url: str) -> str | None:
    """Consulta /api/tags no servidor Ollama caso o modelo padrão não seja encontrado."""
    try:
        resp = requests.get(
            f"{base_url}/api/tags",
            verify=OLLAMA_VERIFY_SSL,
            timeout=10,
        )
        resp.raise_for_status()
        modelos = [m.get("name") for m in resp.json().get("models", []) if m.get("name")]
        return modelos[0] if modelos else None
    except Exception:
        return None


def gerar_json_ollama(
    prompt: str,
    schema_cls: Type[T],
    temperature: float = 0.2,
    max_tokens: int = 500,
) -> T:
    """
    Envia um prompt ao servidor Ollama próprio (via Caddy HTTPS /api/chat) exigindo
    saída JSON estruturada compatível com o schema Pydantic informado.
    """
    if not OLLAMA_BASE_URL:
        raise RuntimeError("OLLAMA_BASE_URL não configurada para fallback local.")

    base_url = OLLAMA_BASE_URL.rstrip("/")
    url = f"{base_url}/api/chat"

    def _chamar(modelo: str) -> requests.Response:
        payload = {
            "model": modelo,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "think": False,
            "keep_alive": "30m",
            "format": schema_cls.model_json_schema(),
            "options": {
                "temperature": temperature,
                "num_ctx": 2048,
                "num_predict": max_tokens,
            },
        }
        return requests.post(
            url,
            json=payload,
            verify=OLLAMA_VERIFY_SSL,
            timeout=OLLAMA_TIMEOUT,
        )

    response = _chamar(OLLAMA_MODEL)
    if response.status_code == 404:
        modelo_alternativo = _descobrir_modelo_disponivel(base_url)
        if modelo_alternativo and modelo_alternativo != OLLAMA_MODEL:
            response = _chamar(modelo_alternativo)

    response.raise_for_status()

    conteudo = response.json().get("message", {}).get("content", "")
    conteudo_limpo = _limpar_json_texto(conteudo)
    return schema_cls.model_validate_json(conteudo_limpo)
