from typing import List, Dict, Any
import math
import re

_model = None

def _get_model():
    global _model
    if _model is not None:
        return _model
    try:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
    except Exception:
        _model = False
    return _model


def _cosine(a, b):
    dot = sum(x*y for x, y in zip(a, b))
    na = math.sqrt(sum(x*x for x in a))
    nb = math.sqrt(sum(x*x for x in b))
    return (dot / (na * nb)) if na and nb else 0.0


def _fallback_similarity(a: str, b: str) -> float:
    # token overlap fallback
    ta = set(re.findall(r"[a-z0-9+#.]+", a.lower()))
    tb = set(re.findall(r"[a-z0-9+#.]+", b.lower()))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def semantic_match(required_skills: List[str], candidate_skills: List[str], resume_text: str, github_evidence: Dict[str, Any]) -> Dict[str, Any]:
    req = [s.strip() for s in (required_skills or []) if s.strip()]
    cand = [s.strip() for s in (candidate_skills or []) if s.strip()]
    if not req:
        # infer minimal requirements from resume presence
        req = ["communication", "projects", "technical skills"]

    evidence_corpus = " \n ".join(cand + [resume_text[:4000]] + [str(x.get('name','')) + ' ' + str(x.get('description','')) for x in (github_evidence.get('evidence') or [])])
    model = _get_model()

    details = []
    matched = []
    missing = []
    for skill in req:
        best = 0.0
        best_source = "no evidence"
        # direct/lexical check
        if re.search(r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])", evidence_corpus.lower()):
            best = 1.0
            best_source = "explicit mention in resume/GitHub evidence"
        else:
            # compare against candidate skills
            for cs in cand:
                if model and model is not False:
                    try:
                        emb = model.encode([skill, cs])
                        sim = float(_cosine(emb[0], emb[1]))
                    except Exception:
                        sim = _fallback_similarity(skill, cs)
                else:
                    sim = _fallback_similarity(skill, cs)
                if sim > best:
                    best = sim
                    best_source = f"closest documented skill: {cs}"
            # compare against whole resume as weak signal
            if model and model is not False and best < 0.45:
                try:
                    emb = model.encode([skill, resume_text[:1000] or skill])
                    sim = float(_cosine(emb[0], emb[1]))
                    if sim > best:
                        best = sim
                        best_source = "semantic similarity to resume text (weak evidence)"
                except Exception:
                    pass

        status = "matched" if best >= 0.60 else ("partial" if best >= 0.35 else "missing")
        row = {
            "requirement": skill,
            "status": status,
            "score": round(best, 3),
            "evidence": best_source if status != "missing" else "No supporting evidence found in resume/GitHub/profile input."
        }
        details.append(row)
        (matched if status == "matched" else missing).append(skill)

    overall = round(100 * sum(d["score"] for d in details) / max(len(details), 1), 1)
    return {
        "required_skills": req,
        "matched": [d["requirement"] for d in details if d["status"] == "matched"],
        "partial": [d["requirement"] for d in details if d["status"] == "partial"],
        "missing": [d["requirement"] for d in details if d["status"] == "missing"],
        "details": details,
        "overall_match_percent": overall,
        "method": "sentence-transformers/all-MiniLM-L6-v2 semantic similarity + lexical evidence checks" if (model and model is not False) else "lexical/token-overlap fallback (sentence-transformers unavailable)"
    }
