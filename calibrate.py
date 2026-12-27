"""Prints best cosine scores for in-scope and out-of-scope questions, to choose THRESHOLD.
Use DIFFERENT questions from test_queries.csv, otherwise you tune on the test set."""
from rag import Retriever

IN_SCOPE = ["How should I organise my revision?", "I keep leaving work until the last night",
            "I miss home a lot", "Who can tell me about repeating a module?",
            "Is there someone I can talk to confidentially?"]
OUT_OF_SCOPE = ["How do I cook rice?", "Who won the cricket match?",
                "What is the canteen menu today?", "How do I renew my passport?",
                "What time does the campus bus leave?"]

r = Retriever.load()
for label, queries in (("IN ", IN_SCOPE), ("OUT", OUT_OF_SCOPE)):
    for q in queries:
        print(f"{label} {r.search(q, k=1)[0]['score']:.3f}  {q}")
