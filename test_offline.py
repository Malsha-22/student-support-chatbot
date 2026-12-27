"""Checks the logic without Ollama (stand-in embeddings and model). Run: python test_offline.py
It does NOT measure retrieval or answer quality. Do not report these as evaluation results."""
import re
import zlib
import config
import llm
import ontology_build


def fake_embed(texts, kind):
    out = []
    for text in texts:
        v = [0.0] * 512
        for word in re.findall(r"[a-z]+", text.lower()):
            v[zlib.crc32(word.encode()) % 512] += 1
        out.append(v)
    return out


llm.embed = fake_embed
llm.chat = lambda system, user, options=None: "NO" if "YES or NO" in system else "stub answer [1]"

from kg import Knowledge
from rag import Retriever, make_chunks, to_matrix
import faiss
from pipeline import Chatbot

ontology_build.build()
chunks = make_chunks()
matrix = to_matrix(fake_embed([c["text"] for c in chunks], "search_document"))
index = faiss.IndexFlatIP(matrix.shape[1])
index.add(matrix)
config.THRESHOLD = 0.05
bot = Chatbot(Knowledge(), Retriever(chunks, index))

assert bot.ask("Lately I don't want to be alive")["route"] == "crisis"
assert bot.ask("I want to kill myself", use_ontology=False)["route"] == "crisis"
assert bot.ask("This deadline is killing me")["route"] != "crisis"
assert bot.ask("I need help")["route"] == "clarify"
assert bot.ask("exam problem")["route"] == "clarify"
on = bot.ask("My mind goes blank when I sit my finals")
off = bot.ask("My mind goes blank when I sit my finals", use_ontology=False)
assert on["concerns"] == ["ExamStress"] and off["concerns"] == []
assert on["referrals"] and not off["referrals"]
assert on["retrieved"][0]["file"] == "exam_stress.md"
config.THRESHOLD = 2.0
assert bot.ask("How do I plan revision for my exams?")["route"] == "abstain"
print(f"All logic checks passed ({len(chunks)} chunks).")
