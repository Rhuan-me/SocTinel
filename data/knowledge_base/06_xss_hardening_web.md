# Playbook 06: Cross-Site Scripting - XSS (MITRE ATT&CK T1059.007)

## Análise de Vetores
Verificar injeção de tags script ou manipuladores de eventos (onload, onerror) em campos de formulário armazenados (Stored XSS) ou parâmetros refletidos na URL (Reflected XSS).

## Mitigação e Defesa em Profundidade
Implementar cabeçalho Content-Security-Policy (CSP) restritivo bloqueando scripts inline não autorizados, configurar flags HttpOnly, Secure e SameSite nos cookies de sessão e aplicar codificação contextual de saída no frontend.
