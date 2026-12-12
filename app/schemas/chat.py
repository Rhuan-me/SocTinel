from typing import List, Literal, Optional
from pydantic import BaseModel, Field

ModoOperacao = Literal["triagem_tecnica", "resumo_executivo", "conscientizacao"]


class MessageItem(BaseModel):
    role: str = Field(..., description="Papel na conversa: 'user' ou 'assistant'")
    content: str = Field(..., description="Conteúdo textual da mensagem")
    descricao_imagem: Optional[str] = Field(
        default=None,
        description="Descrição textual da ilustração gerada no turno anterior, quando houver.",
    )


class ChatRequest(BaseModel):
    mensagem: str = Field(
        ...,
        min_length=3,
        max_length=2000,
        description="Pergunta, alerta ou log de segurança enviado pelo analista.",
    )
    modo: ModoOperacao = Field(
        default="triagem_tecnica",
        description="Perfil de resposta: triagem_tecnica, resumo_executivo ou conscientizacao.",
    )
    historico: Optional[List[MessageItem]] = Field(
        default_factory=list,
        description="Histórico recente da sessão para manter contexto investigativo.",
    )
    gerar_imagem: bool = Field(
        default=True,
        description="Define se o endpoint deve gerar uma ilustração conceitual junto com o texto.",
    )


class RAGChunkDetail(BaseModel):
    fonte: str
    distancia: float
    aprovado: bool


class QualityMetricsResponse(BaseModel):
    score_geral: float
    aderencia_dominio: bool
    acionabilidade: bool
    prompt_visual_valido: bool
    sustentado_no_contexto_nli: bool
    justificativa_juiz: str


class ChatResponse(BaseModel):
    modo_utilizado: ModoOperacao
    analise_texto: str
    prompt_imagem: str
    imagem_base64: Optional[str] = None
    aviso_midia: Optional[str] = None
    chunks_rag_utilizados: List[RAGChunkDetail] = Field(default_factory=list)
    latencia_segundos: float
    metricas_qualidade: QualityMetricsResponse
    aviso_etico: str = (
        "Aviso: Análise gerada por IA para apoio defensivo. "
        "Não substitui perícia humana; valide recomendações com um especialista antes de aplicá-las em produção."
    )
