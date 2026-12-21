import json
from typing import Dict, Any, List
from .config import settings


def _clamp(n, lo=0, hi=100):
    try:
        return max(lo, min(hi, int(round(float(n)))))
    except Exception:
        return lo


def _fallback_report(candidate_name: str, job_title: str, extracted: Dict[str, Any], github: Dict[str, Any], profile: Dict[str, Any], match: Dict[str, Any]) -> Dict[str, Any]:
    matched = match.get("matched", [])
    missing = match.get("missing", [])
    partial = match.get("partial", [])
    match_score = float(match.get("overall_match_percent", 0) or 0)

    # CV quality signals (independent of job match)
    skills = extracted.get("skills") or []
    projects = extracted.get("projects") or []
    experience = extracted.get("experience") or []
    education = extracted.get("education") or []
    certs = extracted.get("certifications") or []
    text_len = int(((extracted.get("resume_extraction") or {}).get("chars_extracted")) or 0)
    github_repos = len((github or {}).get("evidence") or [])
    has_linkedin = bool((profile or {}).get("provided"))
    portfolio_links = extracted.get("portfolio_links") or []
    has_portfolio = bool(portfolio_links)

    quality = 0
    quality += min(25, len(skills) * 2)
    quality += 15 if projects else 0
    quality += 15 if experience else 0
    quality += 10 if education else 0
    quality += 5 if certs else 0
    quality += 10 if github_repos > 0 else 0
    quality += 5 if has_linkedin else 0
    quality += 5 if has_portfolio else 0
    quality += 10 if text_len >= 800 else (5 if text_len >= 300 else 0)
    quality += 5 if len(matched) > 0 else 0
    quality = _clamp(quality)

    # Blend: role match + CV quality
    overall = _clamp(match_score * 0.6 + quality * 0.4)
    cv_rating_out_of_10 = round(overall / 10, 1)

    if overall >= 75:
        verdict = "Good CV"
        verdict_label = "good"
        recommendation = "Strong for this role based on documented evidence (human review still required)."
    elif overall >= 50:
        verdict = "Decent CV, needs improvement"
        verdict_label = "average"
        recommendation = "Promising, but improve evidence/skills before applying (human review still required)."
    else:
        verdict = "Needs work"
        verdict_label = "weak"
        recommendation = "CV needs significant improvement for this role (human review still required)."

    strengths = []
    if matched:
        strengths.append(f"Documented evidence found for: {', '.join(matched[:6])}.")
    if skills:
        strengths.append(f"Detected {len(skills)} relevant skill(s) from the resume.")
    if projects:
        strengths.append("Projects are listed, which helps recruiters verify real work.")
    if experience:
        strengths.append("Experience section/content detected.")
    if education:
        strengths.append("Education details detected.")
    if github.get("evidence"):
        strengths.append(f"Public GitHub evidence includes {len(github['evidence'])} recent repositories.")
    if has_portfolio:
        strengths.append(f"Portfolio link(s) found in the CV ({len(portfolio_links)}), giving recruiters work samples to review.")
    if not strengths:
        strengths.append("Some resume content was extracted, but strong evidence signals were limited.")

    gaps = []
    if missing:
        gaps.append(f"Missing/undocumented for this role: {', '.join(missing[:6])}.")
    if partial:
        gaps.append(f"Weak/partial evidence for: {', '.join(partial[:6])}.")
    if not projects:
        gaps.append("Add 2-3 projects with tech stack, your role, and measurable outcome.")
    if not experience:
        gaps.append("Add experience/internship/volunteer work with impact bullets (what you did + result).")
    if text_len < 300:
        gaps.append("Resume text looks very short or hard to extract; use a clean PDF/DOCX with selectable text.")
    if not github_repos and not (extracted.get("projects") or []):
        gaps.append("Add GitHub links or portfolio evidence so skills/projects can be verified.")
    if profile.get("provided") and not profile.get("manual_profile_provided"):
        gaps.append("LinkedIn URL was provided but not verified content; add a profile summary/export text if possible.")
    if not gaps:
        gaps.append("No major gaps detected from the available documents.")

    improvements = []
    for g in gaps[:5]:
        improvements.append(g)
    if len(improvements) < 3:
        improvements.append("Tailor the top of the CV to the target role and include keywords that match the job requirements.")
    if len(improvements) < 4:
        improvements.append("Use bullet points with metrics (e.g., reduced time by 20%, built X users/features).")

    summary = (
        f"CV verdict for {candidate_name} targeting {job_title}: {verdict} ({cv_rating_out_of_10}/10). "
        f"Role match: {round(match_score,1)}%. CV quality: {quality}/100. "
        "This is evidence-based decision support for human review, not an automatic hiring decision."
    )

    return {
        "verdict": verdict,
        "verdict_label": verdict_label,
        "overall_score": overall,
        "cv_rating_out_of_10": cv_rating_out_of_10,
        "cv_quality_score": quality,
        "role_match_score": round(match_score, 1),
        "summary": summary,
        "strengths": strengths[:6],
        "gaps": gaps[:6],
        "improvements": improvements[:6],
        "recommendation": recommendation,
        "fairness_note": "No automatic rejection/selection was made. Assessment is based only on documented evidence provided (resume/GitHub/user-provided profile) and may be incomplete."
    }


async def generate_ai_report(candidate_name: str, job_title: str, extracted: Dict[str, Any], github: Dict[str, Any], profile: Dict[str, Any], match: Dict[str, Any]) -> Dict[str, Any]:
    """Use LLM for structured, explainable report when configured; otherwise safe fallback."""
    provider = (settings.llm_provider or "openai").lower()
    prompt = {
        "candidate_name": candidate_name,
        "job_title": job_title,
        "extracted": extracted,
        "github_evidence": github,
        "profile_evidence": profile,
        "match": match,
        "instructions": [
            "Give a clear, honest CV verdict for the target role based ONLY on documented evidence.",
            "Do NOT make a final hiring decision and do NOT auto-reject/select.",
            "Be specific and actionable: what is good, what is missing, what to improve.",
            "Return JSON with keys: verdict (string), verdict_label (good|average|weak), overall_score (0-100), cv_rating_out_of_10 (0-10), cv_quality_score (0-100), role_match_score (0-100), summary, strengths (array), gaps (array), improvements (array), recommendation, fairness_note."
        ]
    }

    try:
        if provider == "openai" and settings.openai_api_key and not settings.openai_api_key.startswith("sk-dummy"):
            from openai import OpenAI
            client = OpenAI(api_key=settings.openai_api_key)
            resp = client.chat.completions.create(
                model=settings.llm_model,
                response_format={"type": "json_object"},
                temperature=0,
                messages=[
                    {"role": "system", "content": "You are an expert recruiter assistant. Be factual, evidence-based, and constructive. Output JSON only."},
                    {"role": "user", "content": json.dumps(prompt)}
                ],
            )
            content = resp.choices[0].message.content or "{}"
            data = json.loads(content)
            if isinstance(data, dict) and data.get("summary"):
                data.setdefault("verdict", "Needs human review")
                data.setdefault("verdict_label", "average")
                data.setdefault("overall_score", match.get("overall_match_percent", 0))
                data.setdefault("cv_rating_out_of_10", round(float(data.get("overall_score", 0) or 0)/10, 1))
                data.setdefault("cv_quality_score", match.get("overall_match_percent", 0))
                data.setdefault("role_match_score", match.get("overall_match_percent", 0))
                data.setdefault("strengths", [])
                data.setdefault("gaps", [])
                data.setdefault("improvements", [])
                data.setdefault("recommendation", "Needs human review")
                data.setdefault("fairness_note", "Evidence-based only; for human review.")
                return data

        if provider == "gemini" and settings.gemini_api_key:
            import google.generativeai as genai
            genai.configure(api_key=settings.gemini_api_key)
            model = genai.GenerativeModel(settings.llm_model or "gemini-1.5-flash")
            resp = model.generate_content("Return JSON only.\n" + json.dumps(prompt))
            text = (resp.text or "").strip()
            start = text.find("{"); end = text.rfind("}")
            if start != -1 and end != -1:
                data = json.loads(text[start:end+1])
                if isinstance(data, dict) and data.get("summary"):
                    return data
    except Exception:
        pass

    return _fallback_report(candidate_name, job_title, extracted, github, profile, match)
