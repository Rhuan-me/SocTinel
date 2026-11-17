from typing import List
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from app.core.config import GEMINI_API_KEY, SYSTEM_PROMPT
from app.schemas.chat import MessageItem

class SOCResponse(BaseModel):
    analise_texto: str = Field(
        description="Explicação técnica detalhada, recomendações defensivas e passos de mitigação em Português."
    )
    prompt_imagem: str = Field(
        description="Descrição visual detalhada em INGLÊS para gerar um diagrama ou ilustração conceitual sobre o tema."
    )

class LLMService:
    def __init__(self):
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY não configurada no arquivo .env")
        self.client = genai.Client(api_key=GEMINI_API_KEY)
        self.model = "gemini-3.8-flash"

    def analisar_incidente(
        self, mensagem_delimitada: str, historico: List[MessageItem] | None = None
    ) -> SOCResponse:
        contexto_formatado = ""
        if historico:
            ultimas_mensagens = historico[-6:]  # Mantém as últimas 3 trocas para economizar tokens
            linhas = [f"{msg.role.upper()}: {msg.content}" for msg in ultimas_mensagens]
            contexto_formatado = "Histórico recente da investigação:\n" + "\n".join(linhas) + "\n\n"

        prompt_completo = f"{contexto_formatado}Nova consulta:\n{mensagem_delimitada}"

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt_completo,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=SOCResponse,
                temperature=0.3,
            ),
        )
        return SOCResponse.model_validate_json(response.text)