import base64
import requests
import streamlit as st

API_BASE_URL = "http://127.0.0.1:8000/api/v1"

st.set_page_config(
    page_title="SOCtinel — Assistente de Cibersegurança",
    page_icon="🛡️",
    layout="wide",
)

# Inicialização do estado da sessão
if "mensagens" not in st.session_state:
    st.session_state.mensagens = []

# Barra lateral: Configurações, Status da API e Controles
with st.sidebar:
    st.title("🛡️ SOCtinel")
    st.caption("Copiloto de Resposta a Incidentes & Conscientização")
    st.divider()

    # Verificação de status do backend FastAPI
    try:
        health = requests.get(f"{API_BASE_URL}/health", timeout=2)
        if health.status_code == 200:
            st.success("API Backend: Online")
        else:
            st.warning("API Backend: Instável")
    except requests.exceptions.RequestException:
        st.error("API Backend: Offline (inicie o Uvicorn)")

    st.subheader("Configurações da Análise")
    modos_map = {
        "Triagem Técnica (Analista SOC)": "triagem_tecnica",
        "Resumo Executivo (CISO / Gestão)": "resumo_executivo",
        "Conscientização (Colaboradores)": "conscientizacao",
    }
    modo_selecionado_label = st.selectbox(
        "Perfil de Resposta:",
        options=list(modos_map.keys()),
        index=0,
    )
    modo_codigo = modos_map[modo_selecionado_label]

    gerar_imagem = st.toggle(
        "Gerar ilustração visual (Multimodal)",
        value=True,
        help="Desative para respostas textuais mais rápidas.",
    )

    st.divider()
    if st.button("🗑️ Limpar Histórico da Sessão", width="stretch"):
        st.session_state.mensagens = []
        st.rerun()

# Cabeçalho principal
st.header("🛡️ SOCtinel — Centro de Operações de Segurança")
st.markdown(
    "Descreva um alerta, cole um log suspeito ou tire dúvidas sobre defesa cibernética, "
    "frameworks **MITRE ATT&CK** e playbooks **NIST SP 800-61**."
)

# Renderizar histórico da conversa
for msg in st.session_state.mensagens:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

        if msg["role"] == "assistant":
            if msg.get("imagem_bytes"):
                st.image(
                    msg["imagem_bytes"],
                    caption=f"Ilustração conceitual ({msg.get('modo', '')})",
                    width="stretch",
                )
            elif msg.get("aviso_midia"):
                st.info(msg["aviso_midia"])

            if msg.get("meta"):
                meta = msg["meta"]
                col1, col2, col3 = st.columns(3)
                col1.metric("Score de Qualidade", f"{int(meta['score'] * 100)}%")
                col2.metric("Latência Total", f"{meta['latencia']} s")
                col3.metric("Perfil", meta["modo"])

            if msg.get("aviso_etico"):
                st.caption(f"⚠️ {msg['aviso_etico']}")

# Campo de entrada do usuário
prompt_usuario = st.chat_input("Ex.: Detectamos múltiplas falhas HTTP 401 no /login. Como agir?")

if prompt_usuario:
    # Exibe imediatamente a mensagem enviada pelo usuário
    with st.chat_message("user"):
        st.markdown(prompt_usuario)

    # Prepara o histórico textual já consolidado da sessão
    historico_api = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.mensagens
    ]

    with st.chat_message("assistant"):
        with st.spinner("Analisando cenário defensivo e gerando recursos visuais..."):
            try:
                response = requests.post(
                    f"{API_BASE_URL}/chat",
                    json={
                        "mensagem": prompt_usuario,
                        "modo": modo_codigo,
                        "historico": historico_api,
                        "gerar_imagem": gerar_imagem,
                    },
                    timeout=90,
                )

                if response.status_code == 200:
                    dados = response.json()
                    texto_resposta = dados["analise_texto"]
                    st.markdown(texto_resposta)

                    img_bytes = None
                    if dados.get("imagem_base64"):
                        img_bytes = base64.b64decode(dados["imagem_base64"])
                        st.image(
                            img_bytes,
                            caption=f"Prompt visual: {dados['prompt_imagem']}",
                            width="stretch",
                        )
                    elif dados.get("aviso_midia"):
                        st.info(dados["aviso_midia"])

                    meta_info = {
                        "score": dados["metricas_qualidade"]["score_geral"],
                        "latencia": dados["latencia_segundos"],
                        "modo": dados["modo_utilizado"],
                    }
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Score de Qualidade", f"{int(meta_info['score'] * 100)}%")
                    col2.metric("Latência Total", f"{meta_info['latencia']} s")
                    col3.metric("Perfil", meta_info["modo"])

                    st.caption(f"⚠️ {dados['aviso_etico']}")

                    st.session_state.mensagens.append(
                        {"role": "user", "content": prompt_usuario}
                    )
                    st.session_state.mensagens.append(
                        {
                            "role": "assistant",
                            "content": texto_resposta,
                            "modo": meta_info["modo"],
                            "imagem_bytes": img_bytes,
                            "aviso_midia": dados.get("aviso_midia"),
                            "meta": meta_info,
                            "aviso_etico": dados["aviso_etico"],
                        }
                    )

                elif response.status_code == 400:
                    erro_guardrail = response.json().get("detail", "Solicitação bloqueada.")
                    st.error(f"🛡️ Bloqueio de Segurança: {erro_guardrail}")
                else:
                    st.error(f"Erro na API ({response.status_code}): {response.text}")

            except requests.exceptions.RequestException as e:
                st.error(
                    f"Não foi possível conectar ao backend FastAPI. "
                    f"Certifique-se de que o Uvicorn está rodando. Detalhes: {e}"
                )