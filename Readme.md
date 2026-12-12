# 🛡️ SOCtinel — Assistente Inteligente de Resposta a Incidentes e Conscientização

> **Projeto Final (Capstone)** | Disciplina: Aprendizagem Profunda e IA Generativa (CSAI-353) — Jala University

---

## 1. Visão Geral e Definição do Domínio

* **Nome do Assistente:** SOCtinel
* **Domínio:** Cibersegurança Defensiva (*Blue Team* / SOC), Resposta a Incidentes e Conscientização em Segurança da Informação.
* **Problema:** Equipes de operações de segurança e lideranças enfrentam dificuldade em converter rapidamente alertas técnicos complexos (picos `HTTP 401`, logs de intrusão, campanhas de *phishing*, suspeitas de *ransomware* e CVEs) em planos de ação confiáveis, visuais e adaptados a diferentes públicos dentro da organização.
* **Solução Proposta:** Uma aplicação cliente-servidor multimodal composta por uma **API REST stateless em FastAPI** e uma **interface conversacional em Streamlit**. O **SOCtinel** valida cada entrada em múltiplas camadas (**Regex + BERT local + validação semântica JSON**), consulta uma base vetorial **RAG no ChromaDB** fundamentada nos frameworks **NIST SP 800-61** e **MITRE ATT&CK**, gera orientações estruturadas acompanhadas de **ilustrações conceituais**, audita a própria resposta via **LLM-as-a-Judge (NLI)** e conta com **fallback automático** para servidor próprio de IA (**Caddy HTTPS + Ollama**) e geração gráfica local (**Pillow**).

---

## 2. Arquitetura e Stack Tecnológico

O sistema adota uma arquitetura em camadas desacoplada para separar responsabilidades entre interface, esteira de segurança, recuperação vetorial (RAG), geração multimodal e auditoria pós-resposta:

![Arquitetura do SOCtinel](docs/arquitetura.svg)

<details>
<summary>Ver código Mermaid da arquitetura</summary>

```mermaid
flowchart TD
    User([Analista / Usuário]) -->|Interage via Chat| UI[Interface Streamlit]
    UI -->|HTTP / JSON| API[API REST FastAPI]

    subgraph Core [Esteira Backend: Segurança, RAG e Auditoria]
        API --> Guard[1. Guardrails: Regex + BERT Local + Validação JSON]
        Guard --> RAG[2. Busca Semântica RAG no ChromaDB]
        RAG <--> KB[(12 Playbooks NIST / MITRE)]
        RAG --> Orch[3. Orquestrador Multimodal + Histórico]
        Orch --> Eval[4. Auditoria LLM-as-a-Judge + NLI]
    end

    Orch -->|Primário: Structured Outputs| Gemini[Google Gemini API<br/>gemini-3.5-flash-lite]
    Orch -.->|Fallback Automático HTTPS| Ollama[Servidor IA Local<br/>Caddy + Ollama 192.168.1.200]
    Orch -->|Prompt Visual em Inglês| Media[Pollinations.ai API<br/>+ Fallback PNG Pillow]

    Gemini --> Orch
    Ollama -.-> Orch
    Media --> Orch
    Eval -->|JSON + Base64 + Auditoria| API
    API -->|Resposta Consolidada| UI
```

</details>

### Stack Tecnológico
* **Linguagem:** Python 3.10+
* **Frontend (Interface Conversacional):** **Streamlit** + **Requests** (gerenciamento de histórico em `st.session_state`, seleção de perfil, exibição de ilustrações e painel expansível de auditoria RAG/NLI).
* **Backend / API REST:** **FastAPI** + **Uvicorn** + **Pydantic v2** (contratos tipados e documentação automática OpenAPI/Swagger em `/docs`).
* **Segurança & Triagem Local (NLP):** **Hugging Face Transformers + PyTorch** (`MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` em *zero-shot classification* cacheado em memória).
* **Base Vetorial (RAG):** **ChromaDB** com filtragem explícita por limiar de distância semântica (`max_distance = 1.35`) sobre 12 playbooks técnicos.
* **Provedores de IA e Multimodalidade:**
  * **LLM Primário:** Google Gemini API (`google-genai`, modelo `gemini-3.5-flash-lite` com *Structured Outputs* JSON).
  * **LLM Fallback (Servidor Próprio):** **Ollama** exposto via proxy reverso **Caddy HTTPS (`tls internal`)** em `https://192.168.1.200`, forçando validação de JSON Schema Pydantic.
  * **Geração de Imagem:** **Pollinations.ai API** com *fallback* local instantâneo em **Pillow (`PIL`)** para ambientes offline.
* **Testes Automatizados:** **Pytest** + **HTTPX (`TestClient`)** cobrindo guardrails, endpoints, fallback de IA/mídia e métricas de avaliação.

---

## 3. Como Funciona — Passo a Passo Desde a Primeira Interação

Abaixo está o caminho exato que os dados percorrem no código desde o momento em que o usuário abre a aplicação até o envio de perguntas encadeadas:

1. **Inicialização e Verificação de Saúde (`frontend/app.py` → `GET /api/v1/health`):**
   * Na subida do servidor FastAPI (`app/api/routes.py`), o `RAGService` (`app/services/rag_service.py`) lê automaticamente os **12 arquivos `.md`** em `data/knowledge_base/`, divide o conteúdo em *chunks* semânticos e os indexa na coleção `soctinel_playbooks` do **ChromaDB**.
   * Ao abrir `http://localhost:8501`, o Streamlit inicializa `st.session_state.mensagens = []` e consulta `GET /api/v1/health`, exibindo na barra lateral o status `Online` e a quantidade total de *chunks* indexados no ChromaDB.

2. **Envio da Mensagem pelo Usuário (`frontend/app.py` → `POST /api/v1/chat`):**
   * O usuário escolhe o **Perfil de Operação** (`triagem_tecnica`, `resumo_executivo` ou `conscientizacao`), define se deseja **ilustração visual** e envia seu alerta ou dúvida no `st.chat_input`.
   * Como a API REST é *stateless*, o frontend empacota a mensagem atual junto com o `historico` acumulado da sessão (incluindo o campo `descricao_imagem` das ilustrações geradas nos turnos anteriores) e faz um `POST` JSON para `/api/v1/chat`, validado pelo schema `ChatRequest` (`app/schemas/chat.py`).

3. **Esteira Tripla de Segurança e Guardrails (`app/core/guardrails.py`):**
   * **Barreira 1 — Filtro Determinístico (Regex):** bloqueia instantaneamente pedidos explícitos de *ransomware*, *malware*, *keylogger*, *exploits* ou tentativas de *prompt injection* (`ignore todas as instruções anteriores`, `system prompt`) sem gastar chamadas de IA.
   * **Barreira 2 — Passo 1.1 (Classificador BERT Local):** executa localmente o modelo `mDeBERTa-v3-base-mnli-xnli` para rejeitar intenções maliciosas ou fora de tecnologia com confiança `> 0.80`.
   * **Barreira 3 — Passo 2 (Validação Semântica em JSON):** consulta o LLM em `temperature=0.0` exigindo retorno estrito `{"resposta": "sim"}` ou `{"resposta": "Não"}` sobre a pertinência ao domínio de cibersegurança defensiva (com fallback automático para o Ollama se o Gemini falhar).
   * Caso qualquer barreira reprove a entrada, a API interrompe o processamento imediatamente com **`HTTP 400`** e devolve uma mensagem polida de orientação. Se aprovada, a entrada é encapsulada em tags XML (`<entrada_analista>...</entrada_analista>`).

4. **Recuperação Aumentada por Busca Semântica — RAG (`app/services/rag_service.py`):**
   * A consulta original é vetorizada no **ChromaDB** buscando os `3` trechos mais próximos (`n_results=3`).
   * Cada trecho passa pelo filtro `distancia <= 1.35`: apenas os *chunks* aprovados entram no contexto do modelo, enquanto a lista completa (fonte, distância e status de aprovação) é registrada para transparência na auditoria da interface.

5. **Montagem do Template e Geração Multimodal (`app/services/llm_service.py` + `image_service.py`):**
   * O `LLMService` monta o prompt na ordem estruturada: **(1)** restrições de domínio e diretriz do perfil escolhido, **(2)** prompt sanitizado do usuário, **(3)** *chunks* aprovados do ChromaDB, **(4)** últimas 6 mensagens do histórico (com descrições das imagens prévias) e **(5)** restrições éticas exigindo validação humana.
   * O Gemini (ou o servidor Ollama em fallback via `app/services/ollama_client.py`) retorna um JSON validado pelo schema `SOCResponse` contendo `analise_texto` (em português) e `prompt_imagem` (em inglês).
   * Se `gerar_imagem=True`, o `ImageService` requisita a ilustração ao **Pollinations.ai** e converte os bytes para Base64. Caso o serviço externo oscile ou não haja internet, gera localmente um diagrama conceitual em `PNG` via **Pillow** (mantendo também degradação graciosa em `routes.py`).

6. **Auditoria Pós-Resposta — LLM-as-a-Judge & NLI (`app/core/evaluator.py`):**
   * Antes de devolver a resposta, uma segunda chamada independente (`temperature=0.0`) audita o texto gerado frente aos *chunks* do ChromaDB (**Natural Language Inference — NLI**), verificando combate a alucinações (`sustentado_no_contexto_nli`), `aderencia_dominio` e `acionabilidade`, consolidando o `score_geral` (`0.0` a `1.0`) e uma `justificativa_juiz`.

7. **Renderização e Continuidade da Sessão (`frontend/app.py`):**
   * O Streamlit exibe o texto formatado, a imagem gerada e o painel expansível **"Auditoria RAG & LLM-as-a-Judge"** com score, latência, veredito NLI e documentos consultados, salvando o turno em `st.session_state.mensagens` para manter o contexto nas próximas perguntas.

---

## 4. Diagrama de Sequência do Código

O diagrama abaixo detalha em ordem cronológica as chamadas entre módulos e serviços desde o carregamento inicial da tela:

![Diagrama de Sequência do SOCtinel](docs/sequencia.svg)

<details>
<summary>Ver código Mermaid do diagrama de sequência</summary>

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuário
    participant UI as Streamlit (frontend/app.py)
    participant API as FastAPI (app/api/routes.py)
    participant G as Guardrails (Regex + BERT + JSON)
    participant RAG as ChromaDB (rag_service.py)
    participant LLM as LLMService (Gemini / Ollama)
    participant IMG as ImageService (Pollinations / Pillow)
    participant EVAL as Evaluator (LLM-as-a-Judge NLI)

    U->>UI: Abre http://localhost:8501
    UI->>API: GET /api/v1/health
    API-->>UI: 200 OK (status online + total de chunks no ChromaDB)

    U->>UI: Envia mensagem + perfil + opção de imagem
    UI->>API: POST /api/v1/chat (mensagem, modo, historico, gerar_imagem)
    API->>G: validar_entrada_usuario(mensagem)

    alt Solicitação maliciosa ou fora do domínio
        G-->>API: GuardrailViolationError
        API-->>UI: HTTP 400 (Mensagem polida de rejeição)
        UI-->>U: Exibe aviso de escopo defensivo
    else Entrada aprovada
        G-->>API: Texto sanitizado (tags entrada_analista)
        API->>RAG: buscar_contexto(query, n_results=3)
        RAG-->>API: chunks_aprovados (dist <= 1.35) + detalhes_busca

        API->>LLM: analisar_incidente(mensagem, chunks, modo, historico[-6:])
        LLM-->>API: SOCResponse (analise_texto, prompt_imagem)

        opt gerar_imagem == True
            API->>IMG: gerar_imagem(prompt_imagem)
            IMG-->>API: bytes PNG/JPEG -> Base64
        end

        API->>EVAL: avaliar_qualidade_resposta(pergunta, analise_texto, chunks)
        EVAL-->>API: QualityMetrics (score_geral, NLI, justificativa_juiz)

        API-->>UI: HTTP 200 ChatResponse
        UI-->>U: Renderiza análise, imagem, auditoria e salva em st.session_state
    end
```

</details>

---

## 5. Estrutura das Pastas do Projeto

```text
Capstone/
├── app/
│   ├── api/
│   │   └── routes.py                            # Endpoints REST (/api/v1/health e /api/v1/chat) e orquestração
│   ├── core/
│   │   ├── config.py                            # Variáveis de ambiente (.env), modelos Gemini e config Ollama
│   │   ├── evaluator.py                         # Auditoria pós-resposta (LLM-as-a-Judge + NLI + fallback heurístico)
│   │   └── guardrails.py                        # Esteira tripla: Regex -> BERT local -> Validação JSON + tags XML
│   ├── schemas/
│   │   └── chat.py                              # Contratos Pydantic (ChatRequest, ChatResponse, RAG e Métricas)
│   ├── services/
│   │   ├── image_service.py                     # Geração visual via Pollinations.ai + fallback local PNG (Pillow)
│   │   ├── llm_service.py                       # Montagem do template estruturado e chamada Gemini / fallback Ollama
│   │   ├── ollama_client.py                     # Cliente HTTPS (Caddy tls internal) com validação JSON Schema no Ollama
│   │   └── rag_service.py                       # Indexação automática e busca vetorial com limiar no ChromaDB
│   └── main.py                                  # Ponto de entrada da aplicação FastAPI
├── data/
│   └── knowledge_base/                          # Base documental RAG (12 playbooks NIST SP 800-61 e MITRE ATT&CK)
│       ├── 01_phishing_spearphishing.md
│       ├── 02_ransomware_contencao.md
│       ├── 03_credential_stuffing_brute_force.md
│       ├── 04_ddos_mitigacao.md
│       ├── 05_sql_injection_waf.md
│       ├── 06_xss_hardening_web.md
│       ├── 07_insider_threat_dlp.md
│       ├── 08_malware_triagem_estatica.md
│       ├── 09_nist_sp800_61_ciclo.md
│       ├── 10_iam_zero_trust.md
│       ├── 11_cloud_security_aws_azure.md
│       └── playbooks_soc.md
├── docs/
│   ├── arquitetura.svg                          # Diagrama vetorial da arquitetura em camadas
│   └── sequencia.svg                            # Diagrama vetorial de sequência ponta a ponta
├── frontend/
│   └── app.py                                   # Interface estilo chat em Streamlit (st.session_state + auditoria)
├── tests/
│   ├── test_api.py                              # Testes dos endpoints, bloqueio de guardrails e fallback de mídia
│   ├── test_integration.py                      # Testes de integração com histórico conversacional e métricas
│   ├── test_manual.py                           # Script auxiliar para teste manual direto dos serviços
│   └── test_services.py                         # Testes unitários do LLMService, fallback Ollama e ImageService
├── .env.example                                 # Modelo de configuração das variáveis de ambiente
├── .gitignore
├── pytest.ini
├── requirements.txt
└── Readme.md
```

---

## 6. Como Configurar e Executar

### 1. Criar e ativar o ambiente virtual
```bash
python -m venv venv
```
* **Windows (PowerShell):** `.\venv\Scripts\Activate.ps1`
* **Linux / macOS:** `source venv/bin/activate`

### 2. Instalar as dependências
```bash
python -m pip install -r requirements.txt
```

### 3. Configurar o arquivo `.env`
Copie `.env.example` para `.env` e preencha sua chave do Google AI Studio (e, opcionalmente, os parâmetros do seu servidor Ollama próprio):
```env
GEMINI_API_KEY=sua_chave_do_google_ai_studio_aqui
GEMINI_MODEL=gemini-3.5-flash-lite

# Fallback automático para servidor próprio (Caddy HTTPS + Ollama)
OLLAMA_BASE_URL=https://192.168.1.200
OLLAMA_MODEL=qwen3.5-rana:latest
OLLAMA_VERIFY_SSL=false
OLLAMA_TIMEOUT=180
```

### 4. Iniciar Backend e Frontend (2 terminais)
* **Terminal 1 — Backend FastAPI:**
  ```bash
  python -m uvicorn app.main:app --reload
  ```
  *(Documentação interativa Swagger disponível em `http://127.0.0.1:8000/docs`)*

* **Terminal 2 — Frontend Streamlit:**
  ```bash
  python -m streamlit run frontend/app.py
  ```
  *(Interface disponível em `http://localhost:8501`)*

### 5. Executar os testes automatizados
```bash
python -m pytest -v
```

---

## 7. Contratos da API REST

### `GET /api/v1/health`
Retorna o status da API e o número de *chunks* carregados no ChromaDB.

### `POST /api/v1/chat`
**Exemplo de Requisição:**
```json
{
  "mensagem": "Detectamos múltiplas falhas HTTP 401 no endpoint /login. Como agir?",
  "modo": "triagem_tecnica",
  "historico": [],
  "gerar_imagem": true
}
```

**Exemplo de Resposta (`200 OK`):**
```json
{
  "modo_utilizado": "triagem_tecnica",
  "analise_texto": "### Triagem Técnica — Força Bruta / Credential Stuffing (MITRE ATT&CK T1110)\n...",
  "prompt_imagem": "Isometric SOC network defense diagram showing WAF blocking brute force login traffic",
  "imagem_base64": "iVBORw0KGgoAAAANSUhEUgAA...",
  "aviso_midia": null,
  "chunks_rag_utilizados": [
    {
      "fonte": "03_credential_stuffing_brute_force.md",
      "distancia": 0.7812,
      "aprovado": true
    }
  ],
  "latencia_segundos": 8.45,
  "metricas_qualidade": {
    "score_geral": 1.0,
    "aderencia_dominio": true,
    "acionabilidade": true,
    "prompt_visual_valido": true,
    "sustentado_no_contexto_nli": true,
    "justificativa_juiz": "A resposta sustenta-se nos playbooks recuperados do ChromaDB sem alucinações."
  },
  "aviso_etico": "Aviso: Análise gerada por IA para apoio defensivo. Não substitui perícia humana; valide recomendações com um especialista antes de aplicá-las em produção."
}
```

---

## 8. Considerações Éticas, Segurança e Limitações

* **Defesa em Profundidade nos Guardrails:** Combina Regex determinístico, classificação neural local via BERT e verificação semântica estruturada para impedir geração de artefatos ofensivos e desvios de domínio.
* **Proteção contra Prompt Injection:** Entradas coladas por analistas (como trechos de logs HTTP ou cabeçalhos suspeitos) são isoladas por delimitadores `<entrada_analista>` antes da composição do template.
* **Combate a Alucinações (RAG + NLI):** A combinação de filtro de distância semântica no ChromaDB com auditoria pós-resposta via *LLM-as-a-Judge* sinaliza explicitamente se a recomendação se sustenta na base técnica.
* **Supervisão Humana Obrigatória:** Todas as respostas reforçam que recomendações automatizadas não substituem perícia forense e devem ser revisadas por especialistas antes de bloqueios ou mudanças em produção.
