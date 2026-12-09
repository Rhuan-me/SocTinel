# Playbook 01: Phishing e Spearphishing (MITRE ATT&CK T1566)

## Triagem e Detecção (NIST SP 800-61 - Fase 2)
Analisar cabeçalhos completos da mensagem (Received, Return-Path, Authentication-Results) verificando falhas ou desalinhamento de SPF, DKIM e DMARC. Extrair URLs e anexos em ambiente isolado (sandbox) sem executar links diretamente na estação do analista.

## Contenção e Erradicação (NIST SP 800-61 - Fase 3)
Bloquear o domínio e o IP remetente no Secure Email Gateway (SEG) e no firewall/proxy corporativo. Purgar o e-mail malicioso de todas as caixas de entrada afetadas e revogar sessões ativas (tokens OAuth/SSO) de usuários que clicaram no link ou inseriram credenciais.
