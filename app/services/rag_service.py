from pathlib import Path
from typing import List, Tuple
import chromadb


class RAGService:
    def __init__(
        self,
        kb_dir: str = "data/knowledge_base",
        collection_name: str = "soctinel_playbooks",
        max_distance: float = 1.35,
    ):
        self.kb_dir = Path(kb_dir)
        self.max_distance = max_distance
        self.client = chromadb.Client()
        self.collection = self.client.get_or_create_collection(name=collection_name)

        if self.collection.count() == 0:
            self._carregar_documentos()

    def _carregar_documentos(self) -> None:
        if not self.kb_dir.exists():
            return

        documentos: List[str] = []
        metadados: List[dict] = []
        ids: List[str] = []

        arquivos = sorted(
            [p for p in self.kb_dir.iterdir() if p.suffix.lower() in {".md", ".txt"}]
        )

        idx = 0
        for arquivo in arquivos:
            conteudo = arquivo.read_text(encoding="utf-8").strip()
            if not conteudo:
                continue

            # Divide em chunks por seções/parágrafos para busca semântica granular
            paragrafos = [p.strip() for p in conteudo.split("\n\n") if len(p.strip()) > 40]
            if not paragrafos:
                paragrafos = [conteudo]

            for chunk in paragrafos:
                documentos.append(chunk)
                metadados.append({"fonte": arquivo.name})
                ids.append(f"doc_{idx}")
                idx += 1

        if documentos:
            self.collection.add(
                documents=documentos,
                metadatas=metadados,
                ids=ids,
            )

    def buscar_contexto(self, query: str, n_results: int = 3) -> Tuple[List[str], List[dict]]:
        """
        Consulta o ChromaDB e retorna apenas os chunks cuja distância semântica
        seja menor ou igual a `self.max_distance` (quanto menor, mais próximo).
        """
        if self.collection.count() == 0:
            return [], []

        resultados = self.collection.query(
            query_texts=[query],
            n_results=min(n_results, self.collection.count()),
        )

        chunks_aprovados: List[str] = []
        detalhes_busca: List[dict] = []

        docs = resultados.get("documents", [[]])[0]
        dists = resultados.get("distances", [[]])[0]
        metas = resultados.get("metadatas", [[]])[0]

        for doc, dist, meta in zip(docs, dists, metas):
            aprovado = dist <= self.max_distance
            detalhes_busca.append(
                {
                    "fonte": meta.get("fonte", "desconhecida"),
                    "distancia": round(float(dist), 4),
                    "aprovado": aprovado,
                }
            )
            if aprovado:
                chunks_aprovados.append(f"[Fonte: {meta.get('fonte')}] {doc}")

        return chunks_aprovados, detalhes_busca
