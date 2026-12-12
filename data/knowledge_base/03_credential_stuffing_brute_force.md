# Playbook 03: Credential Stuffing e Força Bruta (MITRE ATT&CK T1110)

## Detecção e Análise de Logs
Monitorar picos anômalos de respostas HTTP 401/403 nos endpoints de autenticação (/login, /api/v1/auth) originados de múltiplos IPs ou ASNs em curto intervalo. Correlacionar tentativas de login bem-sucedidas após sequência de falhas.

## Mitigação e Hardening
Ativar regras de Rate Limiting e bloqueio por reputação de IP no WAF. Forçar redefinição de senha das contas comprometidas, invalidar tokens ativos e exigir Autenticação Multifator (MFA) resistente a phishing (FIDO2/WebAuthn).
