# SOCtinel — Assistente Inteligente de Resposta a Incidentes e Conscientização

---

## 1. Visão Geral e Definição do Domínio

* **Nome do Assistente:** SOCtinel
* **Domínio:** Cibersegurança Defensiva (Blue Team / SOC) e Educação em Segurança da Informação.
* **Problema:** Equipes de segurança e gestores frequentemente enfrentam dificuldade para traduzir alertas técnicos complexos (como logs de intrusão, CVEs e vetores de ataque) em orientações práticas, visuais e executivas rápidas para diferentes níveis técnicos da organização.
* **Caso de Uso / Solução Proposta:** Um chatbot especialista via API que atua como copiloto de análise de segurança. O **SOCtinel** analisa relatórios de ameaças e dúvidas de segurança (texto), gerando **diagramas de arquitetura/fluxo de ataque** (imagem) ou **resumos executivos narrados de incidentes** (áudio) para agilizar a tomada de decisão e a conscientização[cite: 39, 41].

---

## 2. Arquitetura e Stack Tecnológico

O sistema seguirá uma arquitetura em camadas desacoplada para facilitar a manutenção, os testes automatizados e a integração multimodal:

```mermaid
flowchart TD
    User([Analista / Usuário]) -->|Interage via Chat| UI[ Interface Streamlit]
    UI -->|HTTP / JSON| API[API REST FastAPI]
    
    subgraph Core [Orquestração & Segurança]
        API --> Guard[Guardrails & Sanitização]
        Guard --> Orch[Orquestrador SOCtinel]
        Orch <--> Mem[(Histórico de Sessão)]
    end

    Orch -->|Prompt Defensivo + Contexto| Gemini[Google Gemini API<br/>Texto e Raciocínio]
    Orch -->|Solicitação Multimodal| Media[API Multimodal Gratuita<br/>Imagem ou Áudio TTS]

    Gemini -->|Análise Técnica| Orch
    Media -->|Diagrama ou Briefing Narrado| Orch
    Orch -->|Resposta Consolidada| API
    API -->|Payload JSON + Mídia| UI