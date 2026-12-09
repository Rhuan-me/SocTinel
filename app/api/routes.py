import base64
import time
from fastapi import APIRouter, HTTPException
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    QualityMetricsResponse,
    RAGChunkDetail,
)
from app.core.guardrails import validar_entrada_usuario, GuardrailViolationError
from app.core.evaluator import avaliar_qualidade_resposta
from app.services.rag_service import RAGService
from app.services.llm_service import LLMService
from app.services.image_service import ImageService

router = APIRouter()
rag_service = RAGService()


@router.get("/health", tags=["Monitoramento"])
def health_check():
    return {
        "status": "online",
        "service": "SOCtinel Multimodal API",
        "rag_documentos_indexados": rag_service.collection.count(),
    }


@router.post("/chat", response_model=ChatResponse, tags=["Assistente SOC"])
def interagir_chatbot(request: ChatRequest):
    inicio = time.perf_counter()

    # Passos 1.1 (BERT) e 2 (Gemini JSON) + Sanitização
    try:
        mensagem_delimitada = validar_entrada_usuario(request.mensagem)
    except GuardrailViolationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro na validação de segurança: {str(e)}")

    # Passo 3: Busca Semântica na Base de Conhecimento (ChromaDB)
    chunks_aprovados, detalhes_busca = rag_service.buscar_contexto(
        query=request.mensagem,
        n_results=3,
    )

    # Passo 4: Montagem do Contexto e Geração Principal (Gemini)
    try:
        llm = LLMService()
        resposta_llm = llm.analisar_incidente(
            mensagem_delimitada=mensagem_delimitada,
            chunks_contexto=chunks_aprovados,
            modo=request.modo,
            historico=request.historico,
        )
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Falha na comunicação com os provedores de IA (Gemini e servidor local Ollama): {str(e)}",
        )

    # Geração Multimodal (Pollinations.ai) com Degradação Graciosa
    img_base64 = None
    aviso_midia = None

    if request.gerar_imagem:
        try:
            img_service = ImageService()
            img_bytes = img_service.gerar_imagem(resposta_llm.prompt_imagem)
            img_base64 = base64.b64encode(img_bytes).decode("utf-8")
        except Exception:
            aviso_midia = (
                "A ilustração visual está temporariamente indisponível devido à "
                "instabilidade no serviço externo de imagens. A análise técnica foi gerada normalmente."
            )

    # Passo 5: Avaliação Pós-Resposta (LLM-as-a-Judge + Verificação NLI)
    metricas = avaliar_qualidade_resposta(
        pergunta_usuario=request.mensagem,
        analise_texto=resposta_llm.analise_texto,
        prompt_imagem=resposta_llm.prompt_imagem,
        chunks_contexto=chunks_aprovados,
        modo=request.modo,
    )

    latencia = round(time.perf_counter() - inicio, 2)

    return ChatResponse(
        modo_utilizado=request.modo,
        analise_texto=resposta_llm.analise_texto,
        prompt_imagem=resposta_llm.prompt_imagem,
        imagem_base64=img_base64,
        aviso_midia=aviso_midia,
        chunks_rag_utilizados=[RAGChunkDetail(**item) for item in detalhes_busca],
        latencia_segundos=latencia,
        metricas_qualidade=QualityMetricsResponse(**metricas.model_dump()),
    )
