from unittest.mock import patch, MagicMock
from app.services.llm_service import LLMService, SOCResponse
from app.services.image_service import ImageService
from app.core.config import SYSTEM_PROMPT


def test_knowledge_base_loaded_in_prompt():
    """Verifica se a base de conhecimento (playbooks SOC) foi carregada no System Prompt."""
    assert "NIST SP 800-61" in SYSTEM_PROMPT
    assert "MITRE ATT&CK" in SYSTEM_PROMPT


@patch("app.services.llm_service.genai.Client")
def test_llm_service_analisar_incidente(mock_genai_client):
    """Testa se o LLMService processa e valida o JSON estruturado retornado pelo Gemini."""
    mock_response = MagicMock()
    mock_response.text = (
        '{"analise_texto": "Contenção via isolamento de host no EDR.", '
        '"prompt_imagem": "Network isolation diagram in SOC"}'
    )
    mock_genai_client.return_value.models.generate_content.return_value = mock_response

    service = LLMService()
    resultado = service.analisar_incidente("Como conter um ransomware?")

    assert isinstance(resultado, SOCResponse)
    assert "isolamento de host" in resultado.analise_texto
    assert resultado.prompt_imagem == "Network isolation diagram in SOC"


@patch("app.services.llm_service.gerar_json_ollama")
@patch("app.services.llm_service.genai.Client")
def test_llm_service_fallback_ollama(mock_genai_client, mock_ollama):
    """Testa se o LLMService aciona automaticamente o servidor Ollama quando o Gemini falha."""
    mock_genai_client.return_value.models.generate_content.side_effect = RuntimeError("Gemini indisponível")
    mock_ollama.return_value = SOCResponse(
        analise_texto="Resposta gerada via servidor Ollama local com contenção EDR.",
        prompt_imagem="Local SOC server architecture diagram with firewall and EDR",
    )

    service = LLMService()
    resultado = service.analisar_incidente("Como conter um ransomware?")

    assert isinstance(resultado, SOCResponse)
    assert "servidor Ollama" in resultado.analise_texto
    mock_ollama.assert_called_once()


@patch("app.services.image_service.requests.get")
def test_image_service_gerar_imagem(mock_requests_get):
    """Testa se o ImageService codifica a URL corretamente e retorna os bytes da imagem."""
    mock_response = MagicMock()
    mock_response.content = b"\x89PNG\r\n\x1a\nfake_image_bytes"
    mock_response.raise_for_status.return_value = None
    mock_requests_get.return_value = mock_response

    service = ImageService()
    imagem_bytes = service.gerar_imagem("Firewall blocking phishing")

    assert imagem_bytes.startswith(b"\x89PNG")
    mock_requests_get.assert_called_once()


@patch("app.services.image_service.requests.get")
def test_image_service_fallback_local_pillow(mock_requests_get):
    """Testa se o ImageService gera um diagrama PNG local via Pillow quando a API externa falha."""
    mock_requests_get.side_effect = RuntimeError("Sem internet ou timeout no Pollinations")

    service = ImageService()
    imagem_bytes = service.gerar_imagem("Isometric SOC firewall blocking brute force login attempts")

    assert imagem_bytes.startswith(b"\x89PNG")
    assert len(imagem_bytes) > 500
