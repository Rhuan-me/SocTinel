# Playbook 02: Contenção de Ransomware (MITRE ATT&CK T1486)

## Triagem e Isolamento Imediato
Identificar processos suspeitos de criptografia em massa, exclusão de Shadow Copies (vssadmin delete shadows) e movimentação lateral via SMB/RDP. Isolar imediatamente os hosts comprometidos da rede através do EDR mantendo a máquina ligada para preservação da memória RAM volátil.

## Contenção de Rede e Recuperação
Bloquear portas SMB (445) e RDP (3389) entre segmentos internos e desabilitar contas privilegiadas suspeitas no Active Directory. Validar a integridade dos backups offline/imutáveis antes de iniciar a restauração limpa dos servidores.
