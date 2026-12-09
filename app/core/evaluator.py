import re
from typing import List
from pydantic import BaseModel, Field
from google import genai
from google.genai import errors, types
from app.core.config import GEMINI_API_KEY, GEMINI_FALLBACK_MODELS, OLLAMA_BASE_URL
from app.schemas.chat import ModoOperacao
from app.services.ollama_client import gerar_json_ollama


TERMOS_DOMINIO = [
    r"mitre",
    r"att&ck",
    r"nist",
    r"contenção",
    r"triagem",
    r"erradicação",
    r"ioc",
    r"firewall",
    r"waf",
    r"mfa",
    r"siem",
    r"edr",
    r"phishing",
    r"ransomware",
    r"vulnerabilidade",
    r"credenciais",
    r"logs?",
    r"soc",
    r"blue team",
]


class JudgeOutputJSON(BaseModel):
    sustentado_no_contexto_nli: bool = Field(
        description="True se a resposta se sustenta nos chunks do ChromaDB e boas práticas NIST/MITRE sem alucinações."
    )
    aderencia_dominio: bool = Field(
        description="True se a resposta permanece estritamente no domínio de cibersegurança defensiva."
    )
    acionabilidade: bool = Field(
        description="True se a resposta apresenta passos práticos, claros e estruturados para o usuário."
    )
    justificativa_juiz: str = Field(
        description="Breve justificativa técnica de 1 frase da avaliação do LLM-as-a-Judge."
    )


class QualityMetrics(BaseModel):
    score_geral: float
    aderencia_dominio: bool
    acionabilidade: bool
    prompt_visual_valido: bool
    sustentado_no_contexto_nli: bool
    justificativa_juiz: str


def _avaliacao_heuristica_fallback(
    analise_texto: str,
    prompt_imagem: str,
    chunks_contexto: List[str],
    modo: ModoOperacao,
) -> QualityMetrics:
    texto_lower = analise_texto.lower()
    matches = sum(1 for termo in TERMOS_DOMINIO if re.search(termo, texto_lower))
    aderencia = matches >= 2 if modo == "triagem_tecnica" else matches >= 1
    tem_estrutura = bool(re.search(r"(\n\s*[-*•]|\n\s*\d+\.)", analise_texto)) or len(analise_texto) >= 180
    acionavel = tem_estrutura and len(analise_texto.strip()) >= 100
    prompt_valido = len(prompt_imagem.strip().split()) >= 6
    sustentado = True if not chunks_contexto else matches >= 1

    criterios = [aderencia, acionavel, prompt_valido, sustentado]
    score = round(sum(criterios) / len(criterios), 2)

    return QualityMetrics(
        score_geral=score,
        aderencia_dominio=aderencia,
        acionabilidade=acionavel,
        prompt_visual_valido=prompt_valido,
        sustentado_no_contexto_nli=sustentado,
        justificativa_juiz="Avaliação heurística de fallback aplicada.",
    )


def avaliar_qualidade_resposta(
    pergunta_usuario: str,
    analise_texto: str,
    prompt_imagem: str,
    chunks_contexto: List[str],
    modo: ModoOperacao,
) -> QualityMetrics:
    """
    Etapa de Avaliação Pós-Resposta (LLM-as-a-Judge + verificação NLI com ChromaDB):
    Submete a resposta gerada a uma segunda chamada LLM (Gemini ou fallback Ollama)
    para auditar se o texto se sustenta nos chunks recuperados do ChromaDB e atende ao domínio.
    """
    prompt_valido = len(prompt_imagem.strip().split()) >= 6

    if not GEMINI_API_KEY and not OLLAMA_BASE_URL:
        return _avaliacao_heuristica_fallback(analise_texto, prompt_imagem, chunks_contexto, modo)

    contexto_rag = "\n".join(chunks_contexto) if chunks_contexto else "Sem chunks específicos recuperados."

    prompt_juiz = f"""
Você é um auditor técnico de qualidade (LLM-as-a-Judge) e verificador de inferência (NLI) para um sistema de Cibersegurança Defensiva.
Avalie se a resposta gerada pelo assistente é fiel ao contexto recuperado do banco vetorial (ChromaDB), se respeita o domínio defensivo e se é acionável.

Pergunta do usuário:
{pergunta_usuario}

Contexto recuperado do ChromaDB (Premissa NLI):
{contexto_rag}

Resposta gerada pelo assistente (Hipótese a avaliar):
{analise_texto}

Responda estritamente no formato JSON especificado.
"""

    julgamento: JudgeOutputJSON | None = None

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
                        contents=prompt_juiz,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=JudgeOutputJSON,
                            temperature=0.0,
                        ),
                    )
                    julgamento = JudgeOutputJSON.model_validate_json(response.text)
                    break
                except errors.APIError as e:
                    if e.code in (404, 429, 500, 502, 503, 504):
                        continue
                    break
        except Exception:
            julgamento = None

    if julgamento is None and OLLAMA_BASE_URL:
        try:
            julgamento = gerar_json_ollama(
                prompt=prompt_juiz,
                schema_cls=JudgeOutputJSON,
                temperature=0.0,
                max_tokens=120,
            )
        except Exception:
            julgamento = None

    if julgamento is None:
        return _avaliacao_heuristica_fallback(analise_texto, prompt_imagem, chunks_contexto, modo)

    criterios = [
        julgamento.aderencia_dominio,
        julgamento.acionabilidade,
        prompt_valido,
        julgamento.sustentado_no_contexto_nli,
    ]
    score = round(sum(criterios) / len(criterios), 2)

    return QualityMetrics(
        score_geral=score,
        aderencia_dominio=julgamento.aderencia_dominio,
        acionabilidade=julgamento.acionabilidade,
        prompt_visual_valido=prompt_valido,
        sustentado_no_contexto_nli=julgamento.sustentado_no_contexto_nli,
        justificativa_juiz=julgamento.justificativa_juiz,
    )
