# Playbooks de Resposta a Incidentes — SOCtinel Knowledge Base

## 1. Phishing e Engenharia Social (MITRE ATT&CK: T1566)
- **Triagem:** Analisar cabeçalhos (SPF, DKIM, DMARC), extrair URLs/anexos e detonar em sandbox isolada.
- **Contenção:** Bloquear domínios/IPs remetentes no Secure Email Gateway (SEG) e proxy web; revogar tokens de sessão de usuários que clicaram.
- **Erradicação e Recuperação:** Forçar redefinição de senha e validar registros de MFA.

## 2. Ransomware e Execução Maliciosa (MITRE ATT&CK: T1486)
- **Triagem:** Identificar processos anômalos (ex.: `vssadmin delete shadows`), alterações em massa de extensões de arquivo e tráfego C2.
- **Contenção:** Isolar imediatamente os hosts afetados da rede via EDR/NAC; desabilitar contas privilegiadas comprometidas.
- **Erradicação e Recuperação:** Restaurar sistemas a partir de backups offline/imutáveis validados após limpeza completa.

## 3. Força Bruta e Credential Stuffing (MITRE ATT&CK: T1110)
- **Triagem:** Correlacionar picos de falhas HTTP 401/403 e dispersão de ASNs nos logs de autenticação.
- **Contenção:** Ativar bloqueio geográfico/ASN no WAF, aplicar rate limiting estrito e exigir desafio CAPTCHA.
- **Erradicação e Recuperação:** Implementar MFA resistente a phishing (FIDO2) e verificar credenciais em bases de vazamentos.