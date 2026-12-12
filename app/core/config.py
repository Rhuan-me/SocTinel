import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_FALLBACK_MODELS = list(
    dict.fromkeys([GEMINI_MODEL, "gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.6-flash"])
)

# Fallback para servidor próprio de IA (Ollama atrás do Caddy em https://192.168.1.200 com tls internal)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "https://192.168.1.200").strip()
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5-rana:latest").strip()
OLLAMA_VERIFY_SSL = os.getenv("OLLAMA_VERIFY_SSL", "false").strip().lower() in ("1", "true", "yes")
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "180"))


def carregar_base_conhecimento() -> str:
    caminho = Path("data/knowledge_base/playbooks_soc.md")
    if caminho.exists():
        return caminho.read_text(encoding="utf-8")
    return ""


KNOWLEDGE_BASE = carregar_base_conhecimento()

SYSTEM_PROMPT = f"""
Você é o SOCtinel, um assistente especialista em Cibersegurança Defensiva (Blue Team / SOC) e Educação em Segurança da Informação.
Suas regras estritas:
1. Responda sempre em Português do Brasil de forma técnica, estruturada e acionável (baseada em frameworks como NIST SP 800-61 e MITRE ATT&CK).
2. Utilize os playbooks internos abaixo como referência prioritária quando o incidente corresponder aos cenários listados:
{KNOWLEDGE_BASE}
3. Recuse terminantemente qualquer pedido para criar malwares, exploits, scripts de ataque ativo ou engenharia social ofensiva.
4. Sempre que explicar um ataque, arquitetura de rede ou conceito de defesa, forneça também um prompt curto e descritivo em INGLÊS para gerar uma ilustração conceitual/diagrama visual desse cenário.
"""
