"""RAG sobre los PDFs de data/ (mismo esquema que el lab de RAG con ChromaDB).

INDEXACIÓN (una sola vez, con rag/ingest.py)
   PDF ──► texto por página ──► chunks ──► embeddings ──► ChromaDB (data/chroma_db)
CONSULTA (cada pregunta, con buscar())
   pregunta ──► embedding ──► top-k chunks más cercanos (coseno), opcionalmente filtrados por documento

La parte de "generación" la hace el propio agente: la herramienta le regresa los fragmentos
numerados y el agente responde citándolos, igual que build_prompt() en el lab.
"""
import re

import chromadb
from chromadb.utils import embedding_functions
from pypdf import PdfReader

from data_sources.base import DATA_DIR

CHROMA_DIR = DATA_DIR / "chroma_db"
COLECCION = "documentos_enapea"
CHUNK_WORDS = 120  # tamaño máximo de cada chunk, en palabras (igual que en el lab)

# clave del documento -> (archivo en data/, título que se pone en el encabezado de cada chunk)
DOCUMENTOS = {
    "guia_replicadores": (
        "Guia-replicadores2025.pdf",
        "Guía para personas replicadoras PARESS 2025 (México Vivo)",
    ),
    "guia_enapea": (
        "guiaMetodENAPEA.pdf",
        "Guía metodológica para la implementación territorial de la ENAPEA (UNFPA)",
    ),
    "informe_enapea_2024": (
        "Informe_ENAPEA2024.pdf",
        "Informe ejecutivo GIPEA 2024 (CONAPO)",
    ),
}

_coleccion = None


def coleccion():
    """Abre (o crea) la colección persistente. El modelo de embeddings se carga una sola vez.

    multilingual-e5-small: pequeño, corre en CPU y es multilingüe (preguntas y PDFs en español).
    """
    global _coleccion
    if _coleccion is None:
        embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="intfloat/multilingual-e5-small",
            device="cpu",
            normalize_embeddings=True,
        )
        cliente = chromadb.PersistentClient(path=str(CHROMA_DIR))
        _coleccion = cliente.get_or_create_collection(
            COLECCION,
            embedding_function=embedding_fn,
            configuration={"hnsw": {"space": "cosine"}},
        )
    return _coleccion


def dividir_en_chunks(texto: str, max_words: int = CHUNK_WORDS) -> list[str]:
    """Corta el texto de una página en fragmentos de <= max_words palabras sin partir oraciones.

    En los PDFs cada línea es muy corta, así que primero se une todo el texto de la página
    (" ".join(texto.split())), como sugiere el reto 4 del lab.
    """
    texto = " ".join(texto.split())
    piezas, actual = [], []
    for oracion in re.split(r"(?<=[.!?])\s+", texto):
        if actual and len(" ".join(actual + [oracion]).split()) > max_words:
            piezas.append(" ".join(actual))
            actual = []
        actual.append(oracion)
    if actual:
        piezas.append(" ".join(actual))
    return [p for p in piezas if len(p.split()) >= 15]  # se descartan portadas e índices casi vacíos


def chunks_de_pdf(clave: str) -> list[dict]:
    """Lee un PDF de DOCUMENTOS y regresa sus chunks con id, texto y metadatos."""
    archivo, titulo = DOCUMENTOS[clave]
    chunks = []
    for num_pagina, pagina in enumerate(PdfReader(DATA_DIR / archivo).pages, start=1):
        for i, texto in enumerate(dividir_en_chunks(pagina.extract_text() or "")):
            chunks.append({
                "id": f"{clave}-p{num_pagina:03d}-{i:02d}",  # cada chunk necesita un id único
                "text": f"{titulo} — página {num_pagina}\n{texto}",  # encabezado de contexto + texto
                "metadata": {"documento": clave, "pagina": num_pagina},
            })
    return chunks


def buscar(pregunta: str, k: int = 5, documento: str | None = None) -> list[dict]:
    """Los k chunks más parecidos a la pregunta. documento filtra por clave de DOCUMENTOS."""
    where = {"documento": documento} if documento else None
    res = coleccion().query(query_texts=[pregunta], n_results=k, where=where)
    return [
        {"texto": doc, "documento": meta["documento"], "pagina": meta["pagina"], "distancia": round(dist, 3)}
        for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
    ]
