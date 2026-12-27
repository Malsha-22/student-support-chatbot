"""Ingestion, chunking, embeddings, FAISS index and retrieval."""
import json
import faiss
import numpy as np
import config
import llm


def read_document(path):
    head, _, body = path.read_text(encoding="utf-8").partition("\n\n")
    meta = dict(line.split(": ", 1) for line in head.splitlines())
    return meta, body


def chunk(body, size=config.CHUNK_WORDS, overlap=config.CHUNK_OVERLAP):
    """Split at headings, then into overlapping word windows."""
    for section in body.split("\n# "):
        heading, _, text = section.lstrip("# ").partition("\n")
        words = text.split()
        for start in range(0, len(words), size - overlap):
            yield heading.strip(), " ".join(words[start:start + size])
            if start + size >= len(words):
                break


def make_chunks(kb_dir=config.KB_DIR):
    chunks = []
    for path in sorted(kb_dir.glob("*.md")):
        meta, body = read_document(path)
        for i, (heading, text) in enumerate(chunk(body)):
            chunks.append({"id": f"{path.stem}-{i}", "file": path.name, "title": meta["title"],
                           "source": meta["source"], "type": meta["type"],
                           "text": f"{meta['title']}. {heading}. {text}"})
    return chunks


def to_matrix(vectors):
    matrix = np.asarray(vectors, dtype="float32")
    faiss.normalize_L2(matrix)          # inner product == cosine similarity
    return matrix


class Retriever:
    def __init__(self, chunks, index):
        self.chunks, self.index = chunks, index

    @classmethod
    def build(cls):
        chunks = make_chunks()
        matrix = to_matrix(llm.embed([c["text"] for c in chunks], "search_document"))
        index = faiss.IndexFlatIP(matrix.shape[1])
        index.add(matrix)
        config.INDEX_DIR.mkdir(exist_ok=True)
        faiss.write_index(index, str(config.INDEX_DIR / "kb.faiss"))
        (config.INDEX_DIR / "chunks.json").write_text(json.dumps(chunks, indent=2), encoding="utf-8")
        return cls(chunks, index)

    @classmethod
    def load(cls):
        if not (config.INDEX_DIR / "kb.faiss").exists():
            return cls.build()
        chunks = json.loads((config.INDEX_DIR / "chunks.json").read_text(encoding="utf-8"))
        return cls(chunks, faiss.read_index(str(config.INDEX_DIR / "kb.faiss")))

    def search(self, query, preferred_files=(), k=config.TOP_K):
        """Score every chunk, then re-rank using the ontology's preferred documents."""
        vector = to_matrix(llm.embed([query], "search_query"))
        scores, ids = self.index.search(vector, len(self.chunks))
        hits = []
        for score, i in zip(scores[0], ids[0]):
            c = dict(self.chunks[i], score=float(score))
            c["final"] = c["score"] + (config.ONTOLOGY_BOOST if c["file"] in preferred_files else 0)
            hits.append(c)
        return sorted(hits, key=lambda c: -c["final"])[:k]


if __name__ == "__main__":
    r = Retriever.build()
    print(f"Indexed {len(r.chunks)} chunks (dimension {r.index.d})")
    for c in r.chunks:
        print(f"  {c['id']:24} {c['text'][:70]}...")
