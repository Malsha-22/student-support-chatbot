"""Uses the ontology at run time: concept detection, expansion, resources, referrals."""
import re
from owlready2 import World
import config


def normalise(text):
    text = text.lower().replace("\u2019", "").replace("'", "")
    text = re.sub(r"\bcan(not|t)\b", "cannot", text)
    return " " + " ".join(re.findall(r"[a-z0-9]+", text)) + " "


class Knowledge:
    def __init__(self, path=config.ONTOLOGY_FILE):
        self.onto = World().get_ontology(str(path)).load()
        self.concerns = list(self.onto.StudentConcern.instances())

    def detect(self, query):
        """Return [(concern, matched keywords)], strongest match first."""
        q = normalise(query)
        found = []
        for c in self.concerns:
            hits = [k for k in c.keyword if normalise(k) in q]
            if hits:
                found.append((c, hits))
        return sorted(found, key=lambda pair: (-len(pair[1]), pair[0].name))

    def is_crisis(self, concern):
        return isinstance(concern, self.onto.CrisisConcern)

    def crisis(self):
        return self.onto.CrisisRisk

    def related(self, concerns):
        extra = {r for c in concerns for r in c.relatedTo if r not in concerns}
        return sorted(extra, key=lambda c: c.name)

    def recommended_files(self, concerns):
        return {f for c in concerns for d in c.recommendsResource for f in d.fileName}

    def referrals(self, concerns):
        seen = []
        for c in concerns:
            for s in c.requiresReferral:
                if s not in seen:
                    seen.append(s)
        return [f"{s.title[0]}: {s.contact[0]}" for s in seen]

    def facts(self, concerns):
        lines = []
        for c in concerns:
            lines.append(f"Student hasConcern {c.name} ({c.title[0]})")
            lines += [f"{c.name} recommendsResource {d.name}" for d in c.recommendsResource]
            lines += [f"{c.name} requiresReferral {s.name}" for s in c.requiresReferral]
        return lines
