from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.services.llm_service import SOCResponse
from app.core.evaluator import avaliar_qualidade_resposta

client = TestClient(app)

def test_evaluator_metricas_alta_qualidade():
    """Valida se uma resposta técnica completa atinge score máximo (1.0)."""
    texto = (
        "### Triagem de Phishing (MITRE ATT&CK T1566)\n"
        "1. Verificar cabeçalhos SPF, DKIM e DMARC.\n"
        "2. Isolar o endpoint via EDR e revogar sessões ativas.\n"
        "3. Aplicar recomendações do NIST SP 800-61 para contenção."
    )
    prompt_img = "Clean isometric network security diagram showing email gateway blocking phishing attack"

    metricas = avaliar_qualidade_resposta(texto, prompt_img, modo="triagem_tecnica")
    assert metricas.score_geral == 1.0
    assert metricas.aderencia_dominio is True
    assert metricas.acionabilidade is True
    assert metricas.prompt_visual_valido is True

@patch("app.api.routes.ImageService.gerar_imagem")
@patch("app.api.routes.LLMService.analisar_incidente")
def test_fluxo_investigacao_com_historico_e_metricas(mock_analisar, mock_gerar_imagem):
    """Testa integração ponta a ponta com histórico de conversa, imagem e métricas."""
    mock_analisar.return_value = SOCResponse(
        analise_texto=(
            "Com base no alerta anterior, recomendamos:\n"
            "1. Bloquear o IP de origem no Firewall e WAF.\n"
            "2. Correlacionar eventos no SIEM conforme MITRE ATT&CK."
        ),
        prompt_imagem="Isometric SOC firewall blocking malicious IP traffic vector illustration",
    )
    mock_gerar_imagem.return_value = b"\x89PNG_valid_bytes"

    historico_previo = [
        {"role": "user", "content": "Detectamos múltiplas falhas HTTP 401 no endpoint /login."},
        {"role": "assistant", "content": "Isso indica possível tentativa de Credential Stuffing."},
    ]

    response = client.post(
        "/api/v1/chat",
        json={
            "mensagem": "Quais ações imediatas devo tomar agora?",
            "modo": "triagem_tecnica",
            "historico": historico_previo,
            "gerar_imagem": True,
        },
    )

    assert response.status_code == 200
    dados = response.json()
    assert dados["latencia_segundos"] >= 0
    assert dados["metricas_qualidade"]["score_geral"] == 1.0
    assert dados["imagem_base64"] is not None

    # Confirma que o histórico foi repassado corretamente ao LLMService
    _, kwargs = mock_analisar.call_args
    assert len(kwargs["historico"]) == 2