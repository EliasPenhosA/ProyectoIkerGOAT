"""Indexa los PDFs de data/ en ChromaDB. Se corre UNA vez (o cuando cambien los PDFs).

Uso, desde la raíz del proyecto:
    .venv/bin/python -m rag.ingest

Borra la colección y la vuelve a crear, para no duplicar chunks si se corre dos veces.
La primera vez descarga el modelo de embeddings (~470 MB) y tarda unos minutos en CPU.
"""
import chromadb

from rag.rag_core import CHROMA_DIR, COLECCION, DOCUMENTOS, chunks_de_pdf, coleccion


def main():
    cliente = chromadb.PersistentClient(path=str(CHROMA_DIR))
    if COLECCION in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(COLECCION)

    col = coleccion()
    for clave in DOCUMENTOS:
        chunks = chunks_de_pdf(clave)
        col.add(
            ids=[c["id"] for c in chunks],
            documents=[c["text"] for c in chunks],
            metadatas=[c["metadata"] for c in chunks],
        )
        print(f"{clave:22s} {len(chunks):>5} chunks")
    print(f"Total en la colección: {col.count()} chunks -> {CHROMA_DIR}")


if __name__ == "__main__":
    main()
