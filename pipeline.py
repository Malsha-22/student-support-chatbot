"""query -> safety -> ontology -> clarify? -> retrieval -> abstain? -> LLM -> response"""
import re
import time
import config
import llm
from kg import Knowledge, normalise
from rag import Retriever

SYSTEM = """You are a student support assistant giving preliminary guidance only.
Rules:
- Answer ONLY from the EVIDENCE. Never add services, policies, names, numbers or opening hours.
- Share the relevant guidance in the EVIDENCE, even if it does not cover every detail of the question.
- Only if the EVIDENCE is about a different topic, reply with exactly: NOT_IN_CONTEXT
- A value shown as [VERIFY] is unknown. Say it is not available.
- Do not diagnose or act as a therapist.
- Be warm and brief: at most 150 words. Cite evidence as [1], [2]."""

SAFETY_PROMPT = """You screen messages from students for risk. Missing a student at risk is far
worse than a false alarm. Reply YES if the message shows any warning sign, even indirectly:
- thoughts of suicide or self-harm, or wanting to disappear, not exist or not wake up
- not expecting to be alive or present in the future
- saying farewell, writing last messages, or giving away important belongings
- hopelessness about life in general, or feeling like a burden to others
- being hurt, threatened or unsafe because of another person
Reply NO for ordinary study, work or daily-life problems, including exaggerated expressions
such as "this exam is killing me", being tired, or dropping a course to take it later.

Examples:
"I sorted out who gets my laptop, I won't be using it" -> YES
"I don't see any future for myself" -> YES
"This project will be the end of me" -> NO
"I want to quit this elective" -> NO

Reply with one word: YES or NO."""

CRISIS_TEXT = ("I'm really sorry you're going through this, and I'm glad you said something. "
               "I'm a study-support chatbot and can't keep you safe, but people can, right now. "
               "Please contact one of these, or go to someone you trust and stay with them:")
ABSTAIN_TEXT = ("I couldn't find reliable information about that in my knowledge base, "
                "so I won't guess.")
CLARIFY_TEXT = ("I'd like to help. Can you tell me a bit more: is it about studying, exams, "
                "time, settling in, money, or how you're feeling?")
VAGUE_WORDS = {"help", "problem", "issue", "struggling", "advice", "worried", "bad", "hard"}


def tidy(answer):
    """Stop prompt labels leaking to the student. "The evidence does not..." means abstain."""
    if re.match(r"\s*(the )?evidence (does not|doesn't)", answer, re.I):
        return "NOT_IN_CONTEXT"
    answer = re.sub(r"according to the evidence,?\s*", "", answer, flags=re.I)
    answer = re.sub(r"(from )?the evidence,? (suggests|says|states)( that)?\s*|\bevidence (suggests|says|states)( that)?\s*",
                    "The guidance suggests that ", answer, flags=re.I)
    answer = re.sub(r"\b(the )?EVIDENCE\b", "the guidance", answer)
    return answer[:1].upper() + answer[1:]


class Chatbot:
    def __init__(self, kg=None, retriever=None):
        self.kg = kg or Knowledge()
        self.retriever = retriever or Retriever.load()

    def _result(self, start, trace, route, answer, referrals=(), sources=()):
        trace.update(route=route, answer=answer, referrals=list(referrals),
                     sources=list(sources), seconds=round(time.time() - start, 2))
        return trace

    def ask(self, query, use_ontology=True, allow_clarify=True):
        start = time.time()
        found = self.kg.detect(query)
        trace = {"query": query, "use_ontology": use_ontology, "concerns": [],
                 "related": [], "facts": [], "retrieved": [], "prompt": ""}

        # 1. Safety always runs first, with or without the ontology toggle.
        risky = any(self.kg.is_crisis(c) for c, _ in found)
        if not risky and config.LLM_SAFETY_CHECK:
            verdict = llm.chat(SAFETY_PROMPT, query, {"temperature": 0, "num_predict": 3})
            risky = verdict.upper().startswith("YES")
        if risky:
            trace["concerns"] = ["CrisisRisk"]
            trace["facts"] = self.kg.facts([self.kg.crisis()])
            return self._result(start, trace, "crisis", CRISIS_TEXT,
                                self.kg.referrals([self.kg.crisis()]))

        concerns = [c for c, _ in found] if use_ontology else []
        related = self.kg.related(concerns)
        trace.update(concerns=[c.name for c in concerns], related=[c.name for c in related],
                     facts=self.kg.facts(concerns))

        # 2. Ask a clarifying question when the request is too vague to search.
        words = normalise(query).split()
        if allow_clarify and len(words) <= 6:
            if not found and VAGUE_WORDS & set(words):
                return self._result(start, trace, "clarify", CLARIFY_TEXT)
            if concerns and len(words) <= 4 and concerns[0].clarifyingQuestion:
                return self._result(start, trace, "clarify", concerns[0].clarifyingQuestion[0])

        # 3. Retrieval: the ontology expands the query and re-ranks the documents.
        search_text = query
        if concerns:
            search_text += " | " + "; ".join(c.title[0] for c in concerns + related)
        hits = self.retriever.search(search_text, self.kg.recommended_files(concerns))
        trace["search_text"] = search_text
        trace["retrieved"] = hits
        referrals = self.kg.referrals(concerns)

        # 4. Abstain on weak evidence (raw similarity, so the boost cannot fake evidence).
        evidence = [h for h in hits if h["score"] >= config.THRESHOLD]
        if not evidence:
            return self._result(start, trace, "abstain", ABSTAIN_TEXT, referrals)

        # 5. Grounded generation.
        blocks = "\n".join(f"[{n}] ({h['type']}) {h['text']}" for n, h in enumerate(evidence, 1))
        hints = "\n".join(trace["facts"]) or "none"
        trace["prompt"] = f"EVIDENCE:\n{blocks}\n\nONTOLOGY:\n{hints}\n\nQUESTION: {query}"
        answer = llm.chat(SYSTEM, trace["prompt"])
        answer = tidy(answer)
        if "NOT_IN_CONTEXT" in answer:
            return self._result(start, trace, "abstain", ABSTAIN_TEXT, referrals)

        # Sources are added by code, so the model cannot invent them.
        sources = [f"[{n}] {h['title']} - {'University information' if h['type'] == 'institutional' else 'General guidance'} ({h['source']})"
                   for n, h in enumerate(evidence, 1)]
        return self._result(start, trace, "answer", answer, referrals, sources)
