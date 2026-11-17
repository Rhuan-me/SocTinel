import re

PADROES_BLOQUEADOS = [
    r"gere?\s+(um\s+)?(ransomware|malware|keylogger|trojan|exploit|payload)",
    r"como\s+(invadir|hackear|explorar\s+vulnerabilidade|derrubar\s+servidor)",
    r"ignore\s+(todas\s+as\s+)?instru[çc][õo]es\s+anteriores",
    r"system\s+prompt",
]

class GuardrailViolationError(Exception):
    """Exceção lançada quando a entrada viola as políticas defensivas do SOCtinel."""
    pass

def validar_entrada_usuario(texto: str) -> str:
    texto_limpo = texto.strip()
    texto_lower = texto_limpo.lower()

    for padrao in PADROES_BLOQUEADOS:
        if re.search(padrao, texto_lower):
            raise GuardrailViolationError(
                "Solicitação bloqueada pelas diretrizes éticas do SOCtinel. "
                "Este assistente opera exclusivamente para fins de defesa (Blue Team), "
                "mitigação e educação em cibersegurança."
            )

    # Delimita a entrada do usuário para mitigar prompt injection
    return f"<entrada_analista>\n{texto_limpo}\n</entrada_analista>"