from typing import List, Literal, Optional
from pydantic import BaseModel, Field

ModoOperacao = Literal["triagem_tecnica", "resumo_executivo", "conscientizacao"]

class MessageItem(BaseModel):
    role: str = Field(..., description="Papel na conversa: 'user' ou 'assistant'")
    content: str = Field(..., description="Conteúdo textual da mensagem")

class ChatRequest(BaseModel):
    mensagem: str = Field(
        ...,
        min_length=3,
        max_length=2000,
        description="Pergunta, alerta ou log de segurança enviado pelo analista."
    )
    modo: ModoOperacao = Field(
        default="triagem_tecnica",
        description="Perfil de resposta do SOCtinel: triagem_tecnica, resumo_executivo ou conscientizacao."
    )
    historico: Optional[List[MessageItem]] = Field(
        default_factory=list,
        description="Histórico recente da sessão para manter contexto investigativo."
    )
    gerar_imagem: bool = Field(
        default=True,
        description="Define se o endpoint deve gerar uma ilustração conceitual junto com o texto."
    )

class QualityMetricsResponse(BaseModel):
    score_geral: float
    aderencia_dominio: bool
    acionabilidade: bool
    prompt_visual_valido: bool

class ChatResponse(BaseModel):
    modo_utilizado: ModoOperacao
    analise_texto: str
    prompt_imagem: str
    imagem_base64: Optional[str] = None
    aviso_midia: Optional[str] = None
    latencia_segundos: float
    metricas_qualidade: QualityMetricsResponse
    aviso_etico: str = (
        "Aviso: Análise gerada por IA para apoio defensivo. "
        "Valide recomendações antes de aplicá-las em produção."
    )