import urllib.parse
import requests

class ImageService:
    def __init__(self):
        self.base_url = "https://image.pollinations.ai/prompt"

    def gerar_imagem(self, prompt_ingles: str) -> bytes:
        # Codifica o prompt para URL de forma segura
        prompt_codificado = urllib.parse.quote(prompt_ingles)
        url = f"{self.base_url}/{prompt_codificado}?width=1024&height=768&nologo=true"

        response = requests.get(url, timeout=30)
        response.raise_for_status()
        
        return response.content