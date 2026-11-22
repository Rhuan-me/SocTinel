import base64
import time
from fastapi import APIRouter, HTTPException
from app.schemas.chat import ChatRequest, ChatResponse, QualityMetricsResponse
from app.core.guardrails import validar_entrada_usuario, GuardrailViolationError
from app.core.evaluator import avaliar_qualidade_resposta
from app.services.llm_service import LLMService
from app.services.image_service import ImageService

router = APIRouter()

@router.get("/health")
def health_check():
    return {"status": "online", "assistant": "SOCtinel", "version": "0.5.0"}

@router.post("/chat", response_model=ChatResponse)
def interagir_chatbot(payload: ChatRequest):
    inicio = time.perf_counter()

    try:
        mensagem_segura = validar_entrada_usuario(payload.mensagem)
    except GuardrailViolationError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        llm_service = LLMService()
        resultado_llm = llm_service.analisar_incidente(
            mensagem_delimitada=mensagem_segura,
            modo=payload.modo,
            historico=payload.historico,
        )
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Erro ao processar análise textual no Gemini: {str(e)}",
        )

    imagem_b64 = None
    aviso_midia = None

    if payload.gerar_imagem and resultado_llm.prompt_imagem:
        try:
            img_service = ImageService()
            img_bytes = img_service.gerar_imagem(resultado_llm.prompt_imagem)
            imagem_b64 = base64.b64encode(img_bytes).decode("utf-8")
        except Exception:
            aviso_midia = (
                "A ilustração visual está temporariamente indisponível devido à "
                "instabilidade ou limite de taxa do serviço gratuito de imagens."
            )

    metricas = avaliar_qualidade_resposta(
        analise_texto=resultado_llm.analise_texto,
        prompt_imagem=resultado_llm.prompt_imagem,
        modo=payload.modo,
    )
    latencia = round(time.perf_counter() - inicio, 3)

    return ChatResponse(
        modo_utilizado=payload.modo,
        analise_texto=resultado_llm.analise_texto,
        prompt_imagem=resultado_llm.prompt_imagem,
        imagem_base64=imagem_b64,
        aviso_midia=aviso_midia,
        latencia_segundos=latencia,
        metricas_qualidade=QualityMetricsResponse(**metricas.model_dump()),
    )