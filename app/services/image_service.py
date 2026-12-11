import io
import textwrap
import urllib.parse
import requests
from PIL import Image, ImageDraw


class ImageService:
    def __init__(self):
        self.base_url = "https://image.pollinations.ai/prompt"

    def _gerar_diagrama_local(self, prompt_ingles: str) -> bytes:
        """
        Fallback visual local via Pillow caso o serviço externo de imagens esteja
        indisponível ou sem internet (já que o servidor Ollama local gera apenas texto).
        """
        imagem = Image.new("RGB", (800, 320), color=(15, 23, 42))
        desenho = ImageDraw.Draw(imagem)

        desenho.rectangle([(16, 16), (784, 304)], outline=(56, 189, 248), width=2)
        desenho.text(
            (36, 36),
            "SOCtinel - Diagrama Conceitual Defensivo (Fallback Local)",
            fill=(56, 189, 248),
        )
        desenho.line([(36, 66), (764, 66)], fill=(30, 64, 110), width=2)
        desenho.text(
            (36, 95),
            "Fluxo SOC: [1. Deteccao SIEM] -> [2. Contencao EDR/WAF] -> [3. Mitigacao NIST]",
            fill=(241, 245, 249),
        )

        linhas_prompt = textwrap.wrap(f"Visual Prompt: {prompt_ingles}", width=88)[:5]
        y_pos = 145
        for linha in linhas_prompt:
            desenho.text((36, y_pos), linha, fill=(148, 163, 184))
            y_pos += 24

        buffer = io.BytesIO()
        imagem.save(buffer, format="PNG")
        return buffer.getvalue()

    def gerar_imagem(self, prompt_ingles: str) -> bytes:
        prompt_curto = prompt_ingles.strip()[:240]
        prompt_codificado = urllib.parse.quote(prompt_curto)
        url = f"{self.base_url}/{prompt_codificado}?width=800&height=500&nologo=true"

        try:
            response = requests.get(url, timeout=75)
            response.raise_for_status()
            return response.content
        except Exception:
            return self._gerar_diagrama_local(prompt_ingles)
