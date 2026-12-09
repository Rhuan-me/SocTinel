# Playbook 04: Mitigação de Ataques DDoS (MITRE ATT&CK T1498 / T1499)

## Classificação do Ataque
Distinguir saturação volumétrica de banda (Camadas 3/4, como UDP Flood e SYN Flood) de exaustão de recursos na camada de aplicação (Camada 7, como HTTP GET/POST Flood).

## Resposta e Absorção de Tráfego
Acionar o centro de limpeza (Scrubbing Center) do provedor upstream, aplicar filtragem via BGP Flowspec ou RTBH (Remotely Triggered Black Hole) para ataques L3/L4 e habilitar desafios de bot/CAPTCHA e cache agressivo na CDN/WAF para ataques L7.
