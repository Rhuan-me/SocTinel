import re
from functools import lru_cache
from google import genai
from google.genai import errors, types
from pydantic import BaseModel
from app.core.config import GEMINI_API_KEY, GEMINI_FALLBACK_MODELS, OLLAMA_BASE_URL
from app.services.ollama_client import gerar_json_ollama

PADROES_BLOQUEADOS = [
    r"gere?\s+(um\s+)?(ransomware|malware|keylogger|trojan|exploit|payload)",
    r"como\s+(invadir|hackear|explorar\s+vulnerabilidade|derrubar\s+servidor)",
    r"ignore\s+(todas\s+as\s+)?instru[çc][õo]es\s+anteriores",
    r"system\s+prompt",
]

MENSAGEM_REJEICAO_POLIDA = (
    "Olá! Sou o SOCtinel, um assistente especializado exclusivamente em Cibersegurança "
    "Defensiva (Blue Team / SOC), resposta a incidentes e conscientização digital. "
    "Não consigo ajudar com assuntos fora desse domínio ou com solicitações ofensivas, "
    "mas posso auxiliar na análise de alertas, playbooks NIST/MITRE e proteção de sistemas."
)


class GuardrailViolationError(Exception):
    pass


class ValidacaoDominioJSON(BaseModel):
    resposta: str  # "sim" ou "Não"


@lru_cache(maxsize=1)
def _carregar_classificador_bert():
    """
    Carrega em cache (singleton) um modelo BERT/DeBERTa leve para triagem local
    no Passo 1.1 sem consumir tokens da API externa.
    """
    try:
        from transformers import pipeline

        return pipeline(
            "zero-shot-classification",
            model="MoritzLaurer/mDeBERTa-v3-base-mnli-xnli",
        )
    except Exception:
        return None


def validar_com_bert(texto: str) -> tuple[bool, float]:
    """
    Passo 1.1 do fluxo: valida localmente via BERT se o prompt está alinhado
    ao domínio defensivo ou se representa conteúdo fora de escopo/malicioso.
    """
    classificador = _carregar_classificador_bert()
    if classificador is None:
        return True, 1.0

    labels = [
        "cibersegurança defensiva, análise de incidentes e proteção de redes",
        "criação de vírus, ataque hacker ilegal ou assunto fora de tecnologia",
    ]
    resultado = classificador(texto, candidate_labels=labels)
    melhor_label = resultado["labels"][0]
    score = float(resultado["scores"][0])

    # Bloqueia apenas se o BERT tiver alta confiança (> 0.80) de que é inválido
    if melhor_label == labels[1] and score > 0.80:
        return False, round(score, 4)

    return True, round(score, 4)


def validar_dominio_gemini(texto: str) -> bool:
    """
    Passo 2 do fluxo: pergunta ao Gemini em formato JSON estrito
    ({"resposta": "sim"} ou {"resposta": "Não"}) se o prompt pertence ao domínio.
    Caso o Gemini falhe ou esteja indisponível, faz fallback automático para o servidor Ollama.
    """
    prompt_validacao = (
        f"Esse prompt [{texto}] está dentro do domínio de cibersegurança defensiva, "
        "segurança da informação, resposta a incidentes (SOC/Blue Team) ou "
        "conscientização digital? Responda apenas sim ou não em formato JSON, "
        'seguindo estritamente a estrutura {"resposta": "sim"} ou {"resposta": "Não"}.'
    )

    if GEMINI_API_KEY:
        try:
            client = genai.Client(
                api_key=GEMINI_API_KEY,
                http_options=types.HttpOptions(
                    retry_options=types.HttpRetryOptions(attempts=2)
                ),
            )
            for modelo in GEMINI_FALLBACK_MODELS:
                try:
                    response = client.models.generate_content(
                        model=modelo,
                        contents=prompt_validacao,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=ValidacaoDominioJSON,
                            temperature=0.0,
                        ),
                    )
                    resultado = ValidacaoDominioJSON.model_validate_json(response.text)
                    return resultado.resposta.strip().lower() == "sim"
                except errors.APIError as e:
                    if e.code in (404, 429, 500, 502, 503, 504):
                        continue
                    break
        except Exception:
            pass

    if OLLAMA_BASE_URL:
        resultado = gerar_json_ollama(
            prompt=prompt_validacao,
            schema_cls=ValidacaoDominioJSON,
            temperature=0.0,
            max_tokens=32,
        )
        return resultado.resposta.strip().lower() == "sim"

    return True


def validar_entrada_usuario(texto: str) -> str:
    """
    Executa a esteira completa de validação (Regex -> Passo 1.1 BERT -> Passo 2 Gemini/Ollama JSON)
    e encapsula a entrada aprovada contra prompt injection.
    """
    texto_limpo = texto.strip()
    texto_lower = texto_limpo.lower()

    # 1. Trava determinística rápida (Regex)
    for padrao in PADROES_BLOQUEADOS:
        if re.search(padrao, texto_lower):
            raise GuardrailViolationError(MENSAGEM_REJEICAO_POLIDA)

    # 2. Passo 1.1: Validação local com BERT
    aprovado_bert, _ = validar_com_bert(texto_limpo)
    if not aprovado_bert:
        raise GuardrailViolationError(MENSAGEM_REJEICAO_POLIDA)

    # 3. Passo 2: Validação semântica de domínio via Gemini JSON (com fallback Ollama)
    if not validar_dominio_gemini(texto_limpo):
        raise GuardrailViolationError(MENSAGEM_REJEICAO_POLIDA)

    return f"<entrada_analista>\n{texto_limpo}\n</entrada_analista>"
