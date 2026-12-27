"""All settings in one place (report them in section 4/5)."""
from pathlib import Path

ROOT = Path(__file__).parent
KB_DIR = ROOT / "knowledge_base"
INDEX_DIR = ROOT / "index"
ONTOLOGY_FILE = ROOT / "ontology.owl"

LLM_MODEL = "llama3.2"            # use "llama3.2:1b" if you have under 8 GB RAM
EMBED_MODEL = "nomic-embed-text"

CHUNK_WORDS = 90
CHUNK_OVERLAP = 20
TOP_K = 3
THRESHOLD = 0.50                  # minimum cosine similarity; see README, Limitations
ONTOLOGY_BOOST = 0.08             # re-ranking bonus for ontology-recommended documents
LLM_SAFETY_CHECK = True           # second safety layer behind the phrase rules
OPTIONS = {"temperature": 0.1, "num_predict": 350, "num_ctx": 4096, "seed": 42}
