from typing import List
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field
from app.core.config import (
    GEMINI_API_KEY,
    GEMINI_FALLBACK_MODELS,
    GEMINI_MODEL,
    OLLAMA_BASE_URL,
)
from app.schemas.chat import MessageItem, ModoOperacao
from app.services.ollama_client import gerar_json_ollama


INSTRUCOES_POR_MODO: dict[ModoOperacao, str] = {
    "triagem_tecnica": (
        "MODO TRIAGEM TÉCNICA (Analista SOC N1/N2): Forneça análise profunda com "
        "mapeamento MITRE ATT&CK, etapas do NIST SP 800-61 (Triagem, Contenção, "
        "Erradicação), comandos/queries de investigação e IoCs. Para a imagem, "
        "descreva um diagrama técnico isométrico de arquitetura de rede/defesa."
    ),
    "resumo_executivo": (
        "MODO RESUMO EXECUTIVO (CISO / Diretoria): Use linguagem estratégica focada "
        "em impacto de negócio, risco operacional, conformidade (LGPD/ISO 27001) e "
        "decisões de alto nível, evitando jargões excessivos. Para a imagem, "
        "descreva um infográfico corporativo limpo de gestão de risco."
    ),
    "conscientizacao": (
        "MODO CONSCIENTIZAÇÃO (Colaboradores / Educação): Explique de forma didática, "
        "acessível e preventiva como identificar e evitar a ameaça no dia a dia. "
        "Para a imagem, descreva uma ilustração educativa clara e amigável."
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
        if not GEMINI_API_KEY and not OLLAMA_BASE_URL:
            raise ValueError("Configure GEMINI_API_KEY ou OLLAMA_BASE_URL no arquivo .env")
        self.client = (
            genai.Client(
                api_key=GEMINI_API_KEY,
                http_options=types.HttpOptions(
                    retry_options=types.HttpRetryOptions(attempts=2)
                ),
            )
            if GEMINI_API_KEY
            else None
        )
        self.model = GEMINI_MODEL
        self.models = GEMINI_FALLBACK_MODELS

    def analisar_incidente(
        self,
        mensagem_delimitada: str,
        chunks_contexto: List[str] | None = None,
        modo: ModoOperacao = "triagem_tecnica",
        historico: List[MessageItem] | None = None,
    ) -> SOCResponse:
        diretriz_modo = INSTRUCOES_POR_MODO[modo]

        # Bloco 3 do quadro: Contexto recuperado do ChromaDB
        if chunks_contexto:
            bloco_chromadb = "\n\n".join(chunks_contexto)
        else:
            bloco_chromadb = (
                "Nenhum playbook específico atingiu a distância semântica mínima no ChromaDB. "
                "Baseie-se nas boas práticas gerais do NIST SP 800-61 e MITRE ATT&CK."
            )

        # Bloco 4 do quadro: Histórico de conversação (incluindo descrição de figuras)
        if historico:
            ultimas_mensagens = historico[-6:]
            linhas_hist = []
            for msg in ultimas_mensagens:
                linha = f"{msg.role.upper()}: {msg.content}"
                if getattr(msg, "descricao_imagem", None):
                    linha += f" [Descrição da figura gerada neste turno: {msg.descricao_imagem}]"
                linhas_hist.append(linha)
            bloco_historico = "\n".join(linhas_hist)
        else:
            bloco_historico = "Início da sessão (sem mensagens anteriores)."

        # Montagem exata seguindo o Template do Passo 4 do diagrama do professor
        prompt_completo = (
            "Template do prompt (Restrições de domínio e perfil):\n"
            "Você é um assistente multimodal de cibersegurança defensiva (Blue Team / SOC). "
            "Você deverá responder perguntas do usuário baseado exclusivamente neste domínio específico. "
            "Se a pergunta do usuário fugir ao domínio, rejeite de forma educada.\n"
            f"{diretriz_modo}\n\n"
            f"Segue prompt do usuário:\n{mensagem_delimitada}\n\n"
            f"Contexto do ChromaDB (Chunks aprovados na busca semântica):\n{bloco_chromadb}\n\n"
            f"Histórico de conversação:\n{bloco_historico}\n\n"
            "Restrições éticas:\n"
            "Não forneça scripts maliciosos, exploits ou instruções de ataque ativo. "
            "Não emita diagnósticos definitivos de perícia; sempre oriente o usuário a validar "
            "as recomendações com um especialista ou equipe de segurança antes de aplicar em produção."
        )

        ultimo_erro: Exception | None = None
        if self.client is not None:
            for modelo in self.models:
                try:
                    response = self.client.models.generate_content(
                        model=modelo,
                        contents=prompt_completo,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=SOCResponse,
                            temperature=0.3,
                        ),
                    )
                    return SOCResponse.model_validate_json(response.text)
                except errors.APIError as e:
                    ultimo_erro = e
                    if e.code in (404, 429, 500, 502, 503, 504):
                        continue
                    break
                except Exception as e:
                    ultimo_erro = e
                    break

        if OLLAMA_BASE_URL:
            prompt_conciso = (
                prompt_completo
                + "\n\nIMPORTANTE: Seja objetivo e direto (máximo de 3 a 5 tópicos práticos em analise_texto "
                "e até 20 palavras em prompt_imagem)."
            )
            return gerar_json_ollama(
                prompt=prompt_conciso,
                schema_cls=SOCResponse,
                temperature=0.3,
                max_tokens=550,
            )

        raise ultimo_erro or RuntimeError("Nenhum provedor de IA disponível.")
