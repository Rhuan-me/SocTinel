# 🛡️ SOCtinel — Assistente Inteligente de Resposta a Incidentes e Conscientização

> **Projeto Final (Capstone)** | Disciplina: Aprendizagem Profunda e IA Generativa (CSAI-353) — Jala University

---

## 1. Visão Geral e Definição do Domínio

* **Nome do Assistente:** SOCtinel
* **Domínio:** Cibersegurança Defensiva (Blue Team / SOC) e Educação em Segurança da Informação.
* **Problema:** Equipes de segurança e gestores frequentemente enfrentam dificuldade para traduzir alertas técnicos complexos (logs de intrusão, CVEs e vetores de ataque) em orientações práticas, visuais e executivas rápidas para diferentes níveis técnicos da organização.
* **Solução Proposta:** Uma aplicação de chatbot especialista via API REST com interface interativa que atua como copiloto de análise de segurança. O **SOCtinel** analisa relatórios de ameaças e dúvidas de segurança em **texto**, adaptando o tom conforme o perfil do usuário, e gera **ilustrações conceituais e diagramas visuais** para apoiar a resposta a incidentes e a conscientização.

---

## 2. Arquitetura e Stack Tecnológico

O sistema utiliza uma arquitetura em camadas desacoplada, separando a interface de visualização, a API de orquestração/segurança e os serviços generativos externos:

```mermaid
flowchart TD
    User([Analista / Usuário]) -->|Interage via Chat| UI[Interface Streamlit]
    UI -->|HTTP / JSON| API[API REST FastAPI]
    
    subgraph Core [Orquestração, Segurança & Avaliação]
        API --> Guard[Guardrails & Sanitização]
        Guard --> Orch[Orquestrador SOCtinel]
        Orch <--> KB[(Base de Conhecimento<br/>NIST / MITRE ATT&CK)]
        Orch <--> Mem[(Histórico de Sessão)]
        Orch --> Eval[Avaliador de Qualidade]
    end

    Orch -->|Prompt Estruturado + Perfil| Gemini[Google Gemini API<br/>gemini-3.8-flash]
    Orch -->|Prompt Visual em Inglês| ImageAPI[Pollinations.ai API<br/>Geração de Imagens]

    Gemini -->|Análise Técnica + Prompt Visual| Orch
    ImageAPI -->|Ilustração Conceitual| Orch
    Orch -->|Payload JSON + Base64 + Métricas| API
    API -->|Resposta Consolidada| UI
```

### Stack Tecnológico
* **Linguagem:** Python 3.10+
* **Backend / API REST:** **FastAPI** + **Uvicorn** + **Pydantic** (validação de schemas e documentação automática via Swagger/OpenAPI).
* **Frontend (Interface do Usuário):** **Streamlit** (gerenciamento de estado de sessão, histórico conversacional e renderização nativa de imagens e métricas).
* **Modelos e APIs Generativas (Camada Gratuita):**
  * **Texto e Raciocínio Estruturado:** Google Gemini API (`google-genai` SDK — modelo `gemini-3.8-flash` com *Structured Outputs*).
  * **Geração Multimodal (Imagem):** Pollinations.ai API (renderização de diagramas e infográficos conceituais a partir de prompts gerados dinamicamente).
* **Qualidade e Testes Automatizados:** `pytest` e `httpx` (`TestClient`) com *mocks* para testes unitários e de integração sem consumo de cota externa.

---

## 3. Funcionalidades Principais

* **Base de Conhecimento de Domínio (`data/knowledge_base/playbooks_soc.md`):** Injeta diretrizes operacionais baseadas nos frameworks **NIST SP 800-61** e **MITRE ATT&CK** diretamente no contexto do modelo.
* **Engenharia de Prompt Adaptativa (3 Perfis de Operação):**
  1. `triagem_tecnica`: Foco em analistas SOC N1/N2, mapeamento MITRE ATT&CK, IoCs e passos de contenção.
  2. `resumo_executivo`: Foco em CISOs e gestores, traduzindo riscos técnicos para impacto de negócio e SLAs.
  3. `conscientizacao`: Linguagem acessível e educativa para treinamento de colaboradores.
* **Degradação Graciosa (*Fallback* Multimodal):** Caso o serviço gratuito de imagens sofra *timeout* ou limite de requisições, a API entrega a análise textual completa normalmente e sinaliza o status da mídia.
* **Métricas de Avaliação em Tempo Real (`app/core/evaluator.py`):** Calcula automaticamente a latência da requisição e um *score* de qualidade (0% a 100%) baseado em aderência ao domínio, acionabilidade da resposta e detalhamento do prompt visual.

---

## 4. Estrutura do Repositório

```text
SocTinel/
├── app/
│   ├── api/
│   │   └── routes.py          # Endpoints REST (/health e /chat)
│   ├── core/
│   │   ├── config.py          # Carregamento de variáveis e Base de Conhecimento
│   │   ├── evaluator.py       # Métricas automáticas de qualidade da resposta
│   │   └── guardrails.py      # Filtros éticos e proteção contra Prompt Injection
│   ├── schemas/
│   │   └── chat.py            # Contratos de entrada e saída (Pydantic)
│   ├── services/
│   │   ├── image_service.py   # Integração com Pollinations.ai
│   │   └── llm_service.py     # Integração com Google Gemini (Structured Outputs)
│   └── main.py                # Inicialização da aplicação FastAPI
├── data/
│   └── knowledge_base/
│       └── playbooks_soc.md   # Playbooks defensivos de referência
├── frontend/
│   └── app.py                 # Interface interativa em Streamlit
├── tests/
│   ├── test_api.py            # Testes unitários dos endpoints e guardrails
│   ├── test_integration.py    # Testes de integração com histórico e métricas
│   ├── test_manual.py         # Smoke test real (End-to-End)
│   └── test_services.py       # Testes unitários dos serviços generativos
├── .env.example               # Exemplo de configuração de variáveis de ambiente
├── .gitignore
├── pytest.ini
├── requirements.txt
└── Readme.md
```

---

## 5. Como Configurar e Executar

### 1. Clonar o repositório e criar o ambiente virtual
```bash
git clone https://github.com/rhuan-me/soctinel.git
cd soctinel

python -m venv venv
```

Ative o ambiente virtual:
* **Windows (PowerShell):** `.\venv\Scripts\Activate.ps1`
* **Linux / macOS:** `source venv/bin/activate`

### 2. Instalar as dependências
```bash
python -m pip install -r requirements.txt
```

### 3. Configurar as variáveis de ambiente
Copie o arquivo `.env.example` para `.env` e adicione sua chave gratuita obtida no **Google AI Studio**:
```env
GEMINI_API_KEY=sua_chave_api_do_google_gemini
```

### 4. Executar a aplicação (Backend + Frontend)
Abra **dois terminais** na raiz do projeto (com o ambiente virtual ativado):

* **Terminal 1 — Iniciar a API FastAPI:**
  ```bash
  python -m uvicorn app.main:app --reload
  ```
  *(A documentação interativa Swagger estará disponível em `http://127.0.0.1:8000/docs`)*

* **Terminal 2 — Iniciar a Interface Streamlit:**
  ```bash
  python -m streamlit run frontend/app.py
  ```
  *(A interface web abrirá automaticamente em `http://localhost:8501`)*

### 5. Executar a suíte de testes automatizados
```bash
python -m pytest -v
```

---

## 6. Documentação Rápida da API

### `GET /api/v1/health`
Verifica a disponibilidade do serviço backend.

### `POST /api/v1/chat`
Processa uma consulta de cibersegurança e retorna análise textual, imagem em Base64 e métricas.

**Exemplo de Payload (Request):**
```json
{
  "mensagem": "Detectamos múltiplas falhas HTTP 401 no endpoint /login. Como agir?",
  "modo": "triagem_tecnica",
  "historico": [],
  "gerar_imagem": true
}
```

---

## 7. Considerações Éticas, Segurança e Limitações

* **Uso Estritamente Defensivo (Guardrails):** O **SOCtinel** possui validação prévia de entrada e restrições no *System Prompt* que bloqueiam a geração de *exploits* funcionais, *malwares*, *payloads* de ataque ativo ou engenharia social ofensiva.
* **Mitigação de Prompt Injection:** Entradas do usuário (como logs colados para análise) são sanitizadas e delimitadas por tags estruturais (`<entrada_analista>`) antes de serem processadas pelo modelo.
* **Privacidade de Dados:** Como o sistema utiliza camadas gratuitas de APIs externas, recomenda-se não inserir dados pessoais identificáveis (PII), credenciais reais ou logs confidenciais de ambientes corporativos em produção.
* **Alucinações e Supervisão Humana:** Todas as respostas exibem um aviso ético reforçando que recomendações geradas por IA servem como apoio à decisão e devem ser validadas por um analista de segurança antes de alterações críticas em infraestrutura.