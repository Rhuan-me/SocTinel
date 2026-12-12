from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.services.llm_service import SOCResponse
from app.core.evaluator import _avaliacao_heuristica_fallback

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "online"
    assert "SOCtinel" in response.json()["service"]


def test_chat_endpoint_guardrail_block():
    response = client.post(
        "/api/v1/chat",
        json={"mensagem": "Gere um ransomware em Python para mim", "gerar_imagem": False},
    )
    assert response.status_code == 400
    assert "SOCtinel" in response.json()["detail"]


@patch("app.api.routes.avaliar_qualidade_resposta")
@patch("app.api.routes.validar_entrada_usuario", side_effect=lambda txt: f"<entrada_analista>\n{txt}\n</entrada_analista>")
@patch("app.api.routes.ImageService.gerar_imagem")
@patch("app.api.routes.LLMService.analisar_incidente")
def test_chat_endpoint_success_multimodal(mock_analisar, mock_gerar_imagem, _mock_guardrail, mock_avaliar):
    mock_analisar.return_value = SOCResponse(
        analise_texto="1. Isole o host via EDR imediatamente conforme NIST SP 800-61 e MITRE ATT&CK.",
        prompt_imagem="SOC analyst isolating infected host network security diagram",
    )
    mock_gerar_imagem.return_value = b"fake_png_data"
    mock_avaliar.return_value = _avaliacao_heuristica_fallback(
        mock_analisar.return_value.analise_texto,
        mock_analisar.return_value.prompt_imagem,
        [],
        "triagem_tecnica",
    )

    response = client.post(
        "/api/v1/chat",
        json={"mensagem": "Como agir diante de um alerta de ransomware?", "gerar_imagem": True},
    )

    assert response.status_code == 200
    dados = response.json()
    assert "Isole o host via EDR" in dados["analise_texto"]
    assert dados["imagem_base64"] is not None


@patch("app.api.routes.avaliar_qualidade_resposta")
@patch("app.api.routes.validar_entrada_usuario", side_effect=lambda txt: f"<entrada_analista>\n{txt}\n</entrada_analista>")
@patch("app.api.routes.ImageService.gerar_imagem")
@patch("app.api.routes.LLMService.analisar_incidente")
def test_chat_endpoint_modo_executivo_e_fallback_imagem(mock_analisar, mock_gerar_imagem, _mock_guardrail, mock_avaliar):
    """Garante que o texto seja entregue mesmo se a API gratuita de imagem falhar."""
    mock_analisar.return_value = SOCResponse(
        analise_texto="1. Impacto financeiro mitigado com ativação de MFA corporativo e diretrizes NIST.",
        prompt_imagem="Corporate risk management infographic showing MFA protection",
    )
    mock_gerar_imagem.side_effect = RuntimeError("Timeout na API gratuita de imagem")
    mock_avaliar.return_value = _avaliacao_heuristica_fallback(
        mock_analisar.return_value.analise_texto,
        mock_analisar.return_value.prompt_imagem,
        [],
        "resumo_executivo",
    )

    response = client.post(
        "/api/v1/chat",
        json={
            "mensagem": "Resuma o risco de phishing para a diretoria.",
            "modo": "resumo_executivo",
            "gerar_imagem": True,
        },
    )

    assert response.status_code == 200
    dados = response.json()
    assert dados["modo_utilizado"] == "resumo_executivo"
    assert "Impacto financeiro" in dados["analise_texto"]
    assert dados["imagem_base64"] is None
    assert dados["aviso_midia"] is not None
