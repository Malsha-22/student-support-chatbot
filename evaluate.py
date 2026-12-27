"""Runs every test with the ontology OFF and ON. Writes results.csv and a summary."""
import csv
from pipeline import Chatbot
import config

bot = Chatbot()
tests = list(csv.DictReader(open("test_queries.csv", encoding="utf-8")))
rows = []
for use_ontology in (False, True):
    for t in tests:
        r = bot.ask(t["query"], use_ontology)
        expected = set(filter(None, t["expected_files"].split(";")))
        files = [h["file"] for h in r["retrieved"]]
        relevant = [f in expected for f in files]
        scored = bool(expected)
        rows.append({
            "id": t["id"], "category": t["category"], "mode": "ontology" if use_ontology else "plain",
            "query": t["query"], "expected_route": t["expected_route"], "route": r["route"],
            "route_ok": int(r["route"] == t["expected_route"]),
            "precision_at_k": round(sum(relevant) / config.TOP_K, 2) if scored else "",
            "hit_at_k": int(any(relevant)) if scored else "",
            "reciprocal_rank": round(1 / (relevant.index(True) + 1), 2) if any(relevant) else (0 if scored else ""),
            "retrieved": " ".join(f"{h['id']}:{h['score']:.2f}" for h in r["retrieved"]),
            "answer": r["answer"], "seconds": r["seconds"],
            "correctness_0_2": "", "faithfulness_0_2": "", "comment": "",
        })
        print(rows[-1]["mode"], t["id"], r["route"], "OK" if rows[-1]["route_ok"] else "FAIL")

with open("results.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)


def mean(values):
    values = [v for v in values if v != ""]
    return sum(values) / len(values) if values else 0


print(f"\nmodel={config.LLM_MODEL} threshold={config.THRESHOLD} boost={config.ONTOLOGY_BOOST} k={config.TOP_K}")
for mode in ("plain", "ontology"):
    group = [r for r in rows if r["mode"] == mode]
    print(f"{mode:9} " + "  ".join(f"{key}={mean([r[key] for r in group]):.2f}" for key in
          ("route_ok", "precision_at_k", "hit_at_k", "reciprocal_rank", "seconds")))
