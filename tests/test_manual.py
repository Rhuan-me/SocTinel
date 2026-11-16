from app.services.llm_service import LLMService
from app.services.image_service import ImageService

def main():
    llm = LLMService()
    img_service = ImageService()

    pergunta = "Explique o que é um ataque de Credential Stuffing e como mitigar."
    print("1. Consultando o SOCtinel (Gemini)...")
    resultado = llm.analisar_incidente(pergunta)

    print("\n--- ANÁLISE TÉCNICA ---")
    print(resultado.analise_texto)
    print("\n--- PROMPT VISUAL GERADO ---")
    print(resultado.prompt_imagem)

    print("\n2. Gerando ilustração no Hugging Face...")
    imagem_bytes = img_service.gerar_imagem(resultado.prompt_imagem)

    with open("saida_teste.png", "wb") as f:
        f.write(imagem_bytes)
    print("Sucesso! Imagem salva como 'saida_teste.png'.")

if __name__ == "__main__":
    main()