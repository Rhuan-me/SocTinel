# Playbook 11: Resposta a Incidentes em Nuvem (MITRE ATT&CK T1530 / T1098)

## Detecção de Comprometimento Cloud
Monitorar alertas do AWS GuardDuty / Microsoft Defender for Cloud para criação inesperada de usuários IAM, alteração de políticas de bucket S3/Blob para acesso público ou chamadas de API vindas de IPs anômalos no CloudTrail.

## Contenção em Ambiente Cloud
Desativar imediatamente Access Keys comprometidas, aplicar políticas de quarentena (Deny All) na role/usuário afetado, habilitar bloqueio de acesso público em nível de conta e revisar snapshots recentes não autorizados.
