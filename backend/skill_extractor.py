import re
from typing import Dict, List, Any

# Lightweight skill catalog; can be expanded / loaded from DB.
SKILL_CATALOG = [
    "python","java","javascript","typescript","c++","c#","go","rust","sql","nosql",
    "fastapi","django","flask","react","node","express","spring","docker","kubernetes",
    "aws","gcp","azure","postgresql","mysql","mongodb","redis","git","linux",
    "html","css","tailwind","rest","graphql","pandas","numpy","scikit-learn",
    "machine learning","deep learning","nlp","spacy","pytorch","tensorflow",
    "data structures","algorithms","oop","system design","figma","wireframing",
    "user research","prototyping","usability testing","cybersecurity","network security",
    "siem","incident response","threat analysis","penetration testing"
]

EDU_KEYWORDS = ["bachelor", "master", "phd", "b.sc", "m.sc", "bsc", "msc", "university", "college", "degree", "diploma"]
CERT_KEYWORDS = ["certified", "certification", "certificate", "aws certified", "ccna", "ceh", "comptia", "google certified"]

_nlp = None
def _get_nlp():
    global _nlp
    if _nlp is not None:
        return _nlp
    try:
        import spacy
        try:
            _nlp = spacy.load("en_core_web_sm")
        except Exception:
            _nlp = spacy.blank("en")
    except Exception:
        _nlp = False
    return _nlp


def _find_matches(text: str, items: List[str]) -> List[str]:
    tl = text.lower()
    found = []
    for item in items:
        pattern = r"(?<![a-z0-9])" + re.escape(item.lower()) + r"(?![a-z0-9])"
        if re.search(pattern, tl):
            found.append(item)
    # preserve display order, unique
    seen = set(); out = []
    for f in found:
        k = f.lower()
        if k not in seen:
            seen.add(k); out.append(f)
    return out


def extract_skills_and_entities(resume_text: str) -> Dict[str, Any]:
    text = resume_text or ""
    lines = [l.strip() for l in text.splitlines() if l.strip()]

    skills = _find_matches(text, SKILL_CATALOG)

    # also capture "Skills:" lines heuristically
    for line in lines:
        if re.match(r"^(skills|technical skills|technologies)\s*[:\-]", line, re.I):
            parts = re.split(r"[:\-]", line, 1)[1]
            for token in re.split(r"[,|/•·]", parts):
                t = token.strip().lower()
                if 2 <= len(t) <= 40 and t not in [s.lower() for s in skills]:
                    # keep only plausible skill tokens
                    if re.search(r"[a-z]", t):
                        skills.append(token.strip())

    # de-dup skills
    seen=set(); norm=[]
    for s in skills:
        k=s.lower().strip()
        if k and k not in seen:
            seen.add(k); norm.append(s.strip())

    education = [l for l in lines if any(k in l.lower() for k in EDU_KEYWORDS)][:8]
    certifications = [l for l in lines if any(k in l.lower() for k in CERT_KEYWORDS)][:8]

    # projects/experience heuristics
    projects = []
    experience = []
    current = None
    for line in lines:
        ll = line.lower()
        if re.match(r"^(projects?|personal projects?)\b", ll):
            current = "projects"; continue
        if re.match(r"^(experience|work experience|employment)\b", ll):
            current = "experience"; continue
        if re.match(r"^(education|skills|certifications?|summary|objective)\b", ll):
            if ll.startswith("education") or ll.startswith("skills") or ll.startswith("certif") or ll.startswith("summary") or ll.startswith("objective"):
                current = None
            continue
        if current == "projects" and len(line) > 15:
            projects.append(line)
        elif current == "experience" and len(line) > 15:
            experience.append(line)
    projects = projects[:10]
    experience = experience[:10]

    # languages (programming) subset
    prog_langs = [s for s in norm if s.lower() in {"python","java","javascript","typescript","c++","c#","go","rust","sql"}]

    # Optional spaCy entities (best-effort)
    entities = []
    nlp = _get_nlp()
    if nlp and nlp is not False and getattr(nlp, "pipe_names", None) is not None and "ner" in nlp.pipe_names:
        try:
            doc = nlp(text[:10000])
            entities = [{"text": ent.text, "label": ent.label_} for ent in doc.ents][:30]
        except Exception:
            entities = []

    return {
        "skills": norm,
        "programming_languages": prog_langs,
        "education": education,
        "projects": projects,
        "experience": experience,
        "certifications": certifications,
        "entities": entities,
        "extraction_note": "Skills/entities extracted with rule-based matching" + (" + spaCy NER" if entities else " (spaCy NER unavailable or no entities found)") + "."
    }
