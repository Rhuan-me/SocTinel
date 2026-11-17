import base64
from fastapi import APIRouter, HTTPException
from app.schemas.chat import ChatRequest, ChatResponse
from app.core.guardrails import validar_entrada_usuario, GuardrailViolationError
from app.services.llm_service import LLMService
from app.services.image_service import ImageService

router = APIRouter()

@router.get("/health")
def health_check():
    return {"status": "online", "assistant": "SOCtinel", "version": "0.3.0"}

@router.post("/chat", response_model=ChatResponse)
def interagir_chatbot(payload: ChatRequest):
    try:
        mensagem_segura = validar_entrada_usuario(payload.mensagem)
    except GuardrailViolationError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        llm_service = LLMService()
        resultado_llm = llm_service.analisar_incidente(
            mensagem_delimitada=mensagem_segura,
            historico=payload.historico,
        )

        imagem_b64 = None
        if payload.gerar_imagem and resultado_llm.prompt_imagem:
            img_service = ImageService()
            img_bytes = img_service.gerar_imagem(resultado_llm.prompt_imagem)
            imagem_b64 = base64.b64encode(img_bytes).decode("utf-8")

        return ChatResponse(
            analise_texto=resultado_llm.analise_texto,
            prompt_imagem=resultado_llm.prompt_imagem,
            imagem_base64=imagem_b64,
        )

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Erro ao processar solicitação nos serviços generativos: {str(e)}",
        )