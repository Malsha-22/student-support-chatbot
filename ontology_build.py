"""Builds ontology.owl. Edit the data at the bottom, then run: python ontology_build.py"""
from owlready2 import (World, Thing, ObjectProperty, DataProperty,
                       SymmetricProperty, AllDisjoint)
import config


def build(path=config.ONTOLOGY_FILE):
    onto = World().get_ontology("http://example.org/counselling.owl#")
    with onto:
        class Student(Thing): pass
        class StudentConcern(Thing): pass
        class AcademicConcern(StudentConcern): pass
        class WellbeingConcern(StudentConcern): pass
        class FinancialConcern(StudentConcern): pass
        class CrisisConcern(WellbeingConcern): pass
        class SupportResource(Thing): pass
        class GuidanceDocument(SupportResource): pass
        class SupportService(SupportResource): pass
        class ReferralService(SupportService): pass
        AllDisjoint([Student, StudentConcern, SupportResource])

        class hasConcern(ObjectProperty):
            domain = [Student]; range = [StudentConcern]
        class supportedBy(ObjectProperty):
            domain = [StudentConcern]; range = [SupportResource]
        class recommendsResource(ObjectProperty):
            domain = [StudentConcern]; range = [GuidanceDocument]
        class applicableTo(ObjectProperty):
            domain = [GuidanceDocument]; range = [StudentConcern]
            inverse_property = recommendsResource
        class requiresReferral(ObjectProperty):
            domain = [StudentConcern]; range = [ReferralService]
        class relatedTo(ObjectProperty, SymmetricProperty):
            domain = [StudentConcern]; range = [StudentConcern]

        class title(DataProperty): range = [str]
        class description(DataProperty): range = [str]
        class source(DataProperty): range = [str]
        class fileName(DataProperty): range = [str]
        class eligibility(DataProperty): range = [str]
        class contact(DataProperty): range = [str]
        class keyword(DataProperty): range = [str]
        class clarifyingQuestion(DataProperty): range = [str]

        # ---- instances: documents (file names must match knowledge_base/) ----
        def doc(name, heading, file, about):
            lines = (config.KB_DIR / file).read_text(encoding="utf-8").splitlines()
            origin = next(l for l in lines if l.startswith("source: "))[len("source: "):]
            return GuidanceDocument(name, title=[heading], description=[about],
                                    fileName=[file], source=[origin],
                                    eligibility=["All undergraduates"])
        d_study = doc("StudyPlanningGuide", "Study planning basics", "study_planning.md",
                     "How to plan a study week and tackle a difficult subject")
        d_exam = doc("ExamStressGuide", "Managing examination stress", "exam_stress.md",
                     "Coping with revision and anxiety before and during examinations")
        d_time = doc("TimeManagementGuide", "Time management", "time_management.md",
                     "Prioritising tasks and dealing with procrastination")
        d_adjust = doc("AdjustmentGuide", "Settling into university", "adjustment.md",
                     "Homesickness, making friends and general wellbeing")
        d_couns = doc("CounsellingServicePage", "Counselling service", "counselling_service.md",
                     "KDU student counselling, helpline and medical support")
        d_advise = doc("AcademicAdvisingPage", "Academic advising", "academic_advising.md",
                     "Failed modules, repeats, medical approval and fee support")
        d_rules = doc("ExamRulesPage", "KDU examination rules", "exam_rules.md",
                     "Attendance, medical certificates, repeats and deferment")

        # ---- instances: services (VERIFY every contact before submitting) ----
        def service(cls, name, heading, how):
            return cls(name, title=[heading], contact=[how],
                       eligibility=["Registered undergraduates"])
        counsellor = service(ReferralService, "UniversityCounselling",
                             "KDU counselling service",
                             "24/7: Dr. Lakshika 0718424750, Prof. Nishantha 0718424703, "
                             "Dr. Kalpani 0718424321, Mrs. Sewwandi 0756289416")
        adviser = service(ReferralService, "AcademicAdvising",
                          "Faculty of Computing (academic advice)",
                          "Ask your department office, or call +94-11-263-5268")
        affairs = service(ReferralService, "StudentAffairs",
                          "Faculty of Computing office",
                          "+94-11-263-5268")
        crisis = service(ReferralService, "CrisisLine", "Crisis support (24 hours)",
                         "Sri Lanka: 1926 (National Mental Health Helpline); "
                         "or 1333 (CCCline), both 24 hours; immediate danger: 110 or the nearest hospital")

        # ---- instances: concerns ----
        def concern(cls, name, label, words, docs, referrals, question=""):
            c = cls(name, title=[label], keyword=words,
                    clarifyingQuestion=[question] if question else [])
            c.recommendsResource = docs
            c.requiresReferral = referrals
            c.supportedBy = docs + referrals
            return c
        study = concern(AcademicConcern, "StudyDifficulty", "study difficulties and study planning",
            ["study plan", "studying", "failing", "failed", "grades", "gpa", "module", "lecture",
             "assignment", "repeat exam", "cannot understand", "attendance", "medical certificate",
             "defer", "deferment"], [d_study, d_advise, d_rules], [adviser],
            "Is it one particular module, planning your study time, or something about results or repeats?")
        exam = concern(AcademicConcern, "ExamStress", "examination stress",
            ["exam", "exams", "examination", "mind goes blank", "blanking out", "revision", "finals",
             "test anxiety"], [d_exam], [counsellor],
            "Is the worry mainly about how to revise, or about how you feel before or during the exam?")
        timing = concern(AcademicConcern, "TimeManagement", "time management",
            ["time management", "deadline", "deadlines", "procrastinate", "procrastinating",
             "too much to do", "running out of time"], [d_time, d_study], [adviser])
        adjust = concern(WellbeingConcern, "Adjustment", "adjusting to university",
            ["homesick", "lonely", "friends", "new here", "fit in", "hostel life", "settle in"],
            [d_adjust], [counsellor])
        wellbeing = concern(WellbeingConcern, "GeneralWellbeing", "stress and general wellbeing",
            ["stress", "stressed", "anxious", "anxiety", "cannot sleep", "overwhelmed",
             "low mood"], [d_adjust, d_couns], [counsellor],
            "Is this mostly about study pressure, settling in, or how you have been feeling in general?")
        money = concern(FinancialConcern, "FinancialWorry", "financial concerns",
            ["money", "fees", "tuition", "scholarship", "bursary", "financial", "afford", "payment plan"],
            [d_advise], [affairs])
        concern(CrisisConcern, "CrisisRisk", "immediate safety",
            ["suicide", "suicidal", "kill myself", "end my life", "want to die", "dont want to be alive",
             "do not want to be alive", "hurt myself", "harm myself", "self harm", "no reason to live",
             "better off without me", "if i disappeared", "if i just disappeared", "i just disappeared",
             "be a burden", "never wake up", "am a burden", "being abused", "someone is hurting me"], [], [crisis, counsellor])

        concern(AcademicConcern, "ExamRegulations", "examination rules, attendance and medical certificates",
            ["attendance", "medical certificate", "doctors note", "sick", "ill", "missed an exam",
             "missed the exam", "defer", "deferment", "postpone my studies", "repeat exam"],
            [d_rules], [adviser])
        concern(WellbeingConcern, "CounsellingAccess", "contacting a counsellor",
            ["counsellor", "counselling", "counsellors"], [d_couns], [counsellor])

        exam.relatedTo = [timing, wellbeing]
        timing.relatedTo.append(study)
        adjust.relatedTo = [wellbeing]
    onto.save(file=str(path), format="rdfxml")
    return onto


if __name__ == "__main__":
    o = build()
    print(f"Saved {config.ONTOLOGY_FILE.name}: {len(list(o.classes()))} classes, "
          f"{len(list(o.object_properties()))} object properties, "
          f"{len(list(o.data_properties()))} data properties, "
          f"{len(list(o.individuals()))} individuals")
