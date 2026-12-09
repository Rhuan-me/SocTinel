# Playbook 05: SQL Injection e Proteção via WAF (MITRE ATT&CK T1190)

## Identificação de Payloads
Inspecionar logs do servidor web e WAF em busca de caracteres de escape, operadores booleanos (OR 1=1), UNION SELECT ou funções de atraso (SLEEP/BENCHMARK) nos parâmetros de query string, corpo JSON e cabeçalhos HTTP.

## Contenção e Correção Definitiva
Ativar bloqueio imediato das regras OWASP Core Rule Set (CRS) para SQLi no WAF. Na camada de código, substituir consultas concatenadas por Prepared Statements (consultas parametrizadas) e aplicar o princípio do menor privilégio no usuário do banco de dados.
