import re
from pydantic import BaseModel, Field
from app.schemas.chat import ModoOperacao

class QualityMetrics(BaseModel):
    score_geral: float = Field(..., description="Pontuação de 0.0 a 1.0 da qualidade da resposta")
    aderencia_dominio: bool = Field(..., description="Indica se cita termos técnicos/frameworks relevantes")
    acionabilidade: bool = Field(..., description="Indica se apresenta passos práticos ou recomendações claras")
    prompt_visual_valido: bool = Field(..., description="Indica se o prompt visual em inglês tem detalhamento suficiente")

TERMOS_DOMINIO = [
    r"mitre", r"att&ck", r"nist", r"mfa", r"2fa", r"waf", r"siem", r"edr",
    r"ioc", r"contenção", r"mitiga[çc][ãa]o", r"vulnerabilidade", r"phishing",
    r"ransomware", r"autentica[çc][ãa]o", r"firewall", r"risco", r"incidente"
]

def avaliar_qualidade_resposta(
    analise_texto: str, prompt_imagem: str, modo: ModoOperacao
) -> QualityMetrics:
    texto_lower = analise_texto.lower()

    # 1. Aderência ao domínio (verifica presença de conceitos técnicos de defesa)
    matches = sum(1 for termo in TERMOS_DOMINIO if re.search(termo, texto_lower))
    aderencia = matches >= 2 if modo == "triagem_tecnica" else matches >= 1

    # 2. Acionabilidade (verifica estruturação em tópicos/passos e tamanho mínimo útil)
    tem_estrutura = bool(re.search(r"(\n\s*[-*•]|\n\s*\d+\.)", analise_texto)) or len(analise_texto) >= 180
    acionavel = tem_estrutura and len(analise_texto.strip()) >= 100

    # 3. Qualidade do prompt visual (mínimo de 6 palavras descritivas)
    palavras_prompt = len(prompt_imagem.strip().split())
    prompt_valido = palavras_prompt >= 6

    criterios_atendidos = sum([aderencia, acionavel, prompt_valido])
    score = round(criterios_atendidos / 3.0, 2)

    return QualityMetrics(
        score_geral=score,
        aderencia_dominio=aderencia,
        acionabilidade=acionavel,
        prompt_visual_valido=prompt_valido,
    )