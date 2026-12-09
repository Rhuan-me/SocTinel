import base64
import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000/api/v1"

st.set_page_config(
    page_title="SOCtinel | Copiloto Blue Team",
    page_icon="🛡️",
    layout="wide",
)

st.title("🛡️ SOCtinel — Copiloto Multimodal para Blue Team")
st.caption(
    "Arquitetura RAG (ChromaDB) + Validação BERT/Gemini + LLM-as-a-Judge (NLI) | Alinhado ao NIST SP 800-61 e MITRE ATT&CK"
)

# Inicializa estado da sessão (APIs REST são stateless)
if "mensagens" not in st.session_state:
    st.session_state.mensagens = []

# Barra lateral de configurações e monitoramento
with st.sidebar:
    st.header("⚙️ Configurações da Sessão")

    # Verifica saúde do backend e total de documentos indexados no ChromaDB
    try:
        health = requests.get(f"{API_URL}/health", timeout=3).json()
        st.success(f"API Backend: Online ({health.get('rag_documentos_indexados', 0)} chunks no ChromaDB)")
    except Exception:
        st.error("API Backend: Offline (Inicie o Uvicorn na porta 8000)")

    modo_label = st.selectbox(
        "Perfil de Operação:",
        options=[
            ("Triagem Técnica (Analista SOC)", "triagem_tecnica"),
            ("Resumo Executivo (CISO / Diretoria)", "resumo_executivo"),
            ("Conscientização (Colaboradores)", "conscientizacao"),
        ],
        format_func=lambda x: x[0],
    )
    modo_selecionado = modo_label[1]

    gerar_imagem = st.toggle("Gerar ilustração visual (Multimodal)", value=True)

    if st.button("🗑️ Limpar Histórico da Sessão", use_container_width=True):
        st.session_state.mensagens = []
        st.rerun()

    st.divider()
    st.markdown(
        "**Aviso Ético:** Ferramenta exclusiva de apoio defensivo. "
        "Sempre valide recomendações com um especialista antes de aplicá-las em produção."
    )

# Renderiza histórico da conversa na tela
for msg in st.session_state.mensagens:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

        if msg.get("imagem_bytes"):
            st.image(
                msg["imagem_bytes"],
                caption=f"Ilustração conceitual ({msg.get('prompt_imagem', '')})",
                use_container_width=True,
            )

        if msg.get("aviso_midia"):
            st.info(msg["aviso_midia"])

        if msg.get("auditoria"):
            aud = msg["auditoria"]
            with st.expander(
                f"📊 Auditoria RAG & LLM-as-a-Judge | Score: {int(aud['score'] * 100)}% | Latência: {aud['latencia']}s"
            ):
                st.markdown(f"**Veredito LLM-as-a-Judge:** {aud['justificativa_juiz']}")
                st.markdown(
                    f"- **Sustentação NLI (ChromaDB):** {'✅ Sim' if aud['nli'] else '⚠️ Não'}\n"
                    f"- **Aderência ao Domínio:** {'✅ Sim' if aud['aderencia'] else '❌ Não'}\n"
                    f"- **Acionabilidade:** {'✅ Sim' if aud['acionabilidade'] else '❌ Não'}"
                )
                if aud.get("chunks"):
                    st.markdown("**Documentos consultados no ChromaDB (Busca Semântica):**")
                    for c in aud["chunks"]:
                        status_chunk = "✅ Aprovado" if c["aprovado"] else "❌ Rejeitado (distância > limiar)"
                        st.text(f"• {c['fonte']} | Distância: {c['distancia']} ({status_chunk})")

# Caixa de entrada do usuário
prompt_usuario = st.chat_input("Descreva um alerta, log ou dúvida de cibersegurança defensiva...")

if prompt_usuario:
    # Exibe mensagem do usuário imediatamente
    with st.chat_message("user"):
        st.markdown(prompt_usuario)

    # Monta histórico para envio (incluindo descrição de imagens anteriores conforme diagrama)
    historico_payload = [
        {
            "role": m["role"],
            "content": m["content"],
            "descricao_imagem": m.get("prompt_imagem"),
        }
        for m in st.session_state.mensagens
    ]

    st.session_state.mensagens.append({"role": "user", "content": prompt_usuario})

    payload = {
        "mensagem": prompt_usuario,
        "modo": modo_selecionado,
        "historico": historico_payload,
        "gerar_imagem": gerar_imagem,
    }

    with st.chat_message("assistant"):
        with st.spinner("Validando domínio (BERT + Gemini), consultando ChromaDB e gerando análise..."):
            try:
                resp = requests.post(f"{API_URL}/chat", json=payload, timeout=240)

                if resp.status_code == 200:
                    dados = resp.json()
                    texto_resposta = dados["analise_texto"]
                    st.markdown(texto_resposta)

                    img_bytes = None
                    if dados.get("imagem_base64"):
                        img_bytes = base64.b64decode(dados["imagem_base64"])
                        st.image(
                            img_bytes,
                            caption=f"Ilustração conceitual ({dados['prompt_imagem']})",
                            use_container_width=True,
                        )

                    if dados.get("aviso_midia"):
                        st.info(dados["aviso_midia"])

                    metricas = dados["metricas_qualidade"]
                    auditoria_info = {
                        "score": metricas["score_geral"],
                        "latencia": dados["latencia_segundos"],
                        "justificativa_juiz": metricas["justificativa_juiz"],
                        "nli": metricas["sustentado_no_contexto_nli"],
                        "aderencia": metricas["aderencia_dominio"],
                        "acionabilidade": metricas["acionabilidade"],
                        "chunks": dados.get("chunks_rag_utilizados", []),
                    }

                    with st.expander(
                        f"📊 Auditoria RAG & LLM-as-a-Judge | Score: {int(auditoria_info['score'] * 100)}% | Latência: {auditoria_info['latencia']}s"
                    ):
                        st.markdown(f"**Veredito LLM-as-a-Judge:** {auditoria_info['justificativa_juiz']}")
                        st.markdown(
                            f"- **Sustentação NLI (ChromaDB):** {'✅ Sim' if auditoria_info['nli'] else '⚠️ Não'}\n"
                            f"- **Aderência ao Domínio:** {'✅ Sim' if auditoria_info['aderencia'] else '❌ Não'}\n"
                            f"- **Acionabilidade:** {'✅ Sim' if auditoria_info['acionabilidade'] else '❌ Não'}"
                        )
                        if auditoria_info["chunks"]:
                            st.markdown("**Documentos consultados no ChromaDB (Busca Semântica):**")
                            for c in auditoria_info["chunks"]:
                                status_chunk = "✅ Aprovado" if c["aprovado"] else "❌ Rejeitado (distância > limiar)"
                                st.text(f"• {c['fonte']} | Distância: {c['distancia']} ({status_chunk})")

                    st.session_state.mensagens.append(
                        {
                            "role": "assistant",
                            "content": texto_resposta,
                            "imagem_bytes": img_bytes,
                            "prompt_imagem": dados["prompt_imagem"],
                            "aviso_midia": dados.get("aviso_midia"),
                            "auditoria": auditoria_info,
                        }
                    )

                elif resp.status_code == 400:
                    erro_detail = resp.json().get("detail", "Solicitação fora do escopo permitido.")
                    st.warning(f"🛡️ {erro_detail}")
                    st.session_state.mensagens.append({"role": "assistant", "content": f"🛡️ {erro_detail}"})
                else:
                    st.error(f"Erro na API ({resp.status_code}): {resp.text}")

            except Exception as e:
                st.error(f"Falha de conexão com o backend: {e}")
