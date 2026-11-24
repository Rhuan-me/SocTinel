from typing import List
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field
from app.core.config import GEMINI_API_KEY, SYSTEM_PROMPT
from app.schemas.chat import MessageItem, ModoOperacao

INSTRUCOES_POR_MODO: dict[ModoOperacao, str] = {
    "triagem_tecnica": (
        "MODO TRIAGEM TÉCNICA (Analista SOC N1/N2): Forneça análise técnica profunda, "
        "mapeamento MITRE ATT&CK, Indicadores de Comprometimento (IoCs) e comandos/passos de contenção NIST. "
        "Para o prompt_imagem, descreva um diagrama técnico de arquitetura de rede ou fluxo de ataque isométrico."
    ),
    "resumo_executivo": (
        "MODO RESUMO EXECUTIVO (CISO / Gestão): Traduza o risco técnico para impacto de negócio, "
        "criticidade, SLA recomendado e decisões estratégicas, evitando jargão excessivo. "
        "Para o prompt_imagem, descreva um infográfico corporativo limpo de gestão de riscos e proteção de dados."
    ),
    "conscientizacao": (
        "MODO CONSCIENTIZAÇÃO (Colaboradores): Explique a ameaça em linguagem acessível, "
        "com sinais de alerta práticos e boas práticas no dia a dia. "
        "Para o prompt_imagem, descreva uma ilustração educativa amigável de segurança digital e prevenção."
    ),
}

class SOCResponse(BaseModel):
    analise_texto: str = Field(
        description="Explicação estruturada em Português adaptada ao modo de operação solicitado."
    )
    prompt_imagem: str = Field(
        description="Descrição visual detalhada em INGLÊS coerente com o estilo do modo solicitado."
    )

class LLMService:
    def __init__(self):
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY não configurada no arquivo .env")
        self.client = genai.Client(
            api_key=GEMINI_API_KEY,
            http_options=types.HttpOptions(
                retry_options=types.HttpRetryOptions(attempts=2)
            ),
        )
        self.models = ["gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.8-flash"]
        self.model = self.models[0]

    def analisar_incidente(
        self,
        mensagem_delimitada: str,
        modo: ModoOperacao = "triagem_tecnica",
        historico: List[MessageItem] | None = None,
    ) -> SOCResponse:
        diretriz_modo = INSTRUCOES_POR_MODO[modo]
        contexto_formatado = ""

        if historico:
            ultimas_mensagens = historico[-6:]
            linhas = [f"{msg.role.upper()}: {msg.content}" for msg in ultimas_mensagens]
            contexto_formatado = "Histórico recente da investigação:\n" + "\n".join(linhas) + "\n\n"

        prompt_completo = (
            f"Diretriz de Perfil:\n{diretriz_modo}\n\n"
            f"{contexto_formatado}"
            f"Nova consulta:\n{mensagem_delimitada}"
        )

        ultimo_erro: Exception | None = None
        for modelo in self.models:
            try:
                response = self.client.models.generate_content(
                    model=modelo,
                    contents=prompt_completo,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        response_mime_type="application/json",
                        response_schema=SOCResponse,
                        temperature=0.3,
                    ),
                )
                return SOCResponse.model_validate_json(response.text)
            except errors.APIError as e:
                ultimo_erro = e
                if e.code in (429, 500, 502, 503, 504):
                    continue
                raise

        raise ultimo_erro  # type: ignore[misc]