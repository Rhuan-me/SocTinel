from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from app.core.config import GEMINI_API_KEY, SYSTEM_PROMPT

class SOCResponse(BaseModel):
    analise_texto: str = Field(
        description="Explicação técnica detalhada, recomendações defensivas e passos de mitigação em Português."
    )
    prompt_imagem: str = Field(
        description="Descrição visual detalhada em INGLÊS para gerar um diagrama ou ilustração conceitual sobre o tema (ex: 'Clean cybersecurity network architecture diagram showing firewall blocking phishing attack, flat vector style')."
    )

class LLMService:
    def __init__(self):
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY não configurada no arquivo .env")
        self.client = genai.Client(api_key=GEMINI_API_KEY)
        self.model = "gemini-3.8-flash"

    def analisar_incidente(self, mensagem_usuario: str) -> SOCResponse:
        response = self.client.models.generate_content(
            model=self.model,
            contents=mensagem_usuario,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=SOCResponse,
                temperature=0.3,
            ),
        )
        return SOCResponse.model_validate_json(response.text)