# Student Support Chatbot: ontology-enhanced RAG

A local prototype that gives undergraduates preliminary guidance on study, exams, time
management, settling in, examination rules, finance and counselling support. It is not
diagnosis, therapy or a replacement for a counsellor.

## How it works
Question -> safety check -> ontology concept detection -> clarify if vague -> FAISS
retrieval with ontology re-ranking -> abstain if evidence is weak -> local LLM answer
-> sources and referrals added by code.

## Requirements
Windows (tested), Python 3.14.2, [Ollama](https://ollama.com) 0.40.25, about 5 GB free disk
space for models and packages, and several GB of free RAM.

## Setup and run (PowerShell)
    ollama pull llama3.2
    ollama pull nomic-embed-text
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe ontology_build.py   # creates ontology.owl
    .\.venv\Scripts\python.exe test_offline.py     # logic checks, no model needed
    .\.venv\Scripts\python.exe rag.py              # builds the index
    .\.venv\Scripts\python.exe -m streamlit run app.py
    .\.venv\Scripts\python.exe evaluate.py         # writes results.csv

Re-run `rag.py` after editing `knowledge_base/`, and `ontology_build.py` after editing
the ontology. `calibrate.py` prints similarity scores used to choose the threshold.

## Files
| File | Purpose |
|---|---|
| `app.py` | Streamlit interface |
| `pipeline.py` | Integration, safety, abstention |
| `rag.py` | Ingestion, chunking, FAISS retrieval |
| `ontology_build.py`, `kg.py`, `ontology.owl` | Ontology and its use at run time |
| `llm.py`, `config.py` | Ollama calls and settings |
| `knowledge_base/` | Documents, each with its source |
| `test_queries.csv`, `results/` | Test questions and recorded runs |

## Test results (30 December 2026, 22 questions)
| Measure | Ontology off | Ontology on |
|---|---|---|
| Expected route | 20/22 | 20/22 |
| Precision at 3 | 0.62 | 0.64 |
| Mean reciprocal rank | 0.92 | 1.00 |

Retrieval measures cover the 13 questions with an expected document. Both settings took the expected
route 20 times, but failed on different questions: with the ontology, T10 and T17 were declined
although relevant text was retrieved; without it, T12 and T22 were answered when they should not have been.
The full run is `results/results_submission.csv`. Earlier runs used different documents,
prompts or question sets, so they are a development history, not like-for-like comparisons.

## Limitations
- The small local model can miss indirect signs of risk. In a set of five risk messages
  it caught two before a prompt change and four after. Do not rely on it to detect a crisis.
- It can give incomplete answers, leaving out conditions that matter.
- Concept detection uses exact keywords, so other wordings can be missed.
- In-scope and out-of-scope similarity scores overlapped in calibration.
- General study and wellbeing guidance comes from other institutions, not KDU.
- Contacts and rules were recorded in December 2026 and may change. Two KDU documents give
  different reduced attendance minimums (60% and 70%).

## Crisis support (Sri Lanka)
1926 or 1333, both 24 hours; 110 in an emergency.

## Credits and use of generative AI
The code, the ontology, the test questions and the knowledge-base summaries were drafted
with the assistance of Claude (Anthropic). The evaluation scores were suggested by AI tools and reviewed by the author. The author ran the system on their own computer, carried out the
tests and recorded the results. Sources are listed at the top of each document in
`knowledge_base/`.
Libraries: Ollama, FAISS, Owlready2, NumPy, Streamlit. Models: Llama 3.2, nomic-embed-text.
