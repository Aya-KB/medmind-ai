import json
import re
from pathlib import Path

import chromadb
from fastembed import TextEmbedding
from pypdf import PdfReader

DATA_DIR = Path("data/sources")
META_FILE = Path("data/sources_meta.json")
DB_DIR = "chroma_db"
EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

model = TextEmbedding(EMBED_MODEL)
client = chromadb.PersistentClient(path=DB_DIR)
collection = client.get_or_create_collection("medical", metadata={"hnsw:space": "cosine"})

# filigrane des PDF Cairn (date de téléchargement + adresse IP) : à ne jamais indexer
WATERMARK = re.compile(r"(?:CNAMTS|JLE)\s*\|\s*T[ée]l[ée]charg[ée] le \d{2}/\d{2}/\d{4} sur \S+\s*\(IP:\s*[\d.]+\)", re.I)
IP = re.compile(r"\(IP:\s*[\d.]+\)")


def load_meta():
    if META_FILE.exists():
        return json.loads(META_FILE.read_text(encoding="utf-8"))
    return {}


def clean(text: str) -> str:
    return IP.sub(" ", WATERMARK.sub(" ", text))


def read_file(path: Path, meta: dict):
    """Retourne une liste de (numero_page, texte), en sautant les pages indiquées dans la fiche."""
    skip = set(meta.get("skip_pages", []))
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(str(path))
        layout = meta.get("layout", True)
        out = []
        for i, p in enumerate(reader.pages):
            if (i + 1) in skip:
                continue
            t = p.extract_text(extraction_mode="layout") if layout else p.extract_text()
            out.append((i + 1, clean(t or "")))
        return out
    return [(1, clean(path.read_text(encoding="utf-8")))]


def chunk(text: str, size: int = 800, overlap: int = 150):
    text = re.sub(r"\s+", " ", text).strip()
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start:start + size])
        start += size - overlap
    return chunks


def main():
    metas = load_meta()
    ids, docs, metadatas, files = [], [], [], set()
    for path in sorted(DATA_DIR.iterdir()):
        if path.suffix.lower() not in {".pdf", ".txt", ".md"}:
            continue
        meta = metas.get(path.name, {})
        label = meta["title"].replace(".", "") if meta.get("title") else path.name
        offset = int(meta.get("page_offset", 0))
        n = 0
        for page, text in read_file(path, meta):
            for j, c in enumerate(chunk(text)):
                if len(c) < 50:
                    continue
                ids.append(f"{path.stem}-p{page}-c{j}")
                docs.append(c)
                metadatas.append({"source": label, "page": page + offset, "file": path.name,
                                  "audience": meta.get("audience", "public"), "url": meta.get("url", "")})
                n += 1
        files.add(path.name)
        print(f"Lu : {path.name} ({n} extraits)")

    if not docs:
        print("Aucun document trouvé dans data/sources.")
        return

    for name in files:  # évite les anciens extraits d'un fichier réimporté
        collection.delete(where={"file": name})
    embeddings = [e.tolist() for e in model.embed(docs)]
    for i in range(0, len(docs), 500):
        collection.upsert(ids=ids[i:i + 500], documents=docs[i:i + 500],
                          metadatas=metadatas[i:i + 500], embeddings=embeddings[i:i + 500])
    print(f"{len(docs)} chunks indexés.")


if __name__ == "__main__":
    main()