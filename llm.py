"""The only file that talks to Ollama (runs on localhost)."""
import ollama
import config


def embed(texts, kind):
    """kind is 'search_document' or 'search_query' (prefixes nomic-embed-text expects)."""
    inputs = [f"{kind}: {t}" for t in texts]
    return ollama.embed(model=config.EMBED_MODEL, input=inputs)["embeddings"]


def chat(system, user, options=None):
    reply = ollama.chat(
        model=config.LLM_MODEL,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}],
        options=options or config.OPTIONS,
    )
    return reply["message"]["content"].strip()
