import json
import re
from typing import Dict, Any, List
from .config import settings

# Generates role-specific technical interview questions based on requirements + documented projects.


def _fallback_questions(job_title: str, required_skills: List[str], extracted: Dict[str, Any], match: Dict[str, Any]) -> List[Dict[str, str]]:
    skills = (required_skills or extracted.get("skills") or ["problem solving"])[:6]
    projects = extracted.get("projects") or []
    questions = []
    if projects:
        questions.append({
            "category": "project",
            "question": f"Walk me through one project you listed that is most relevant to the {job_title} role. What was your specific contribution?",
            "rationale": "Validates documented project experience and ownership."
        })
    for skill in skills[:4]:
        questions.append({
            "category": "technical",
            "question": f"Can you explain how you have used {skill} in practice? Describe a concrete example and the trade-offs you considered.",
            "rationale": f"Tests documented/required skill: {skill}."
        })
    for gap in (match.get("missing") or [])[:2]:
        questions.append({
            "category": "gap-probe",
            "question": f"The application shows limited evidence for {gap}. What exposure do you have to it, and how would you approach learning or applying it?",
            "rationale": "Explores an evidence gap without making an automatic judgment."
        })
    questions.append({
        "category": "communication",
        "question": "Describe a time you had to explain a technical decision to a non-technical stakeholder. What was the outcome?",
        "rationale": "Assesses communication and collaboration."
    })
    # dedupe by question
    seen=set(); out=[]
    for q in questions:
        k=q["question"].strip().lower()
        if k not in seen:
            seen.add(k); out.append(q)
    return out[:8]


async def generate_interview_questions(job_title: str, required_skills: List[str], extracted: Dict[str, Any], match: Dict[str, Any]) -> List[Dict[str, str]]:
    provider = (settings.llm_provider or "openai").lower()
    payload = {"job_title": job_title, "required_skills": required_skills, "extracted": extracted, "match": match}
    try:
        if provider == "openai" and settings.openai_api_key and not settings.openai_api_key.startswith("sk-dummy"):
            from openai import OpenAI
            client = OpenAI(api_key=settings.openai_api_key)
            resp = client.chat.completions.create(
                model=settings.llm_model,
                response_format={"type": "json_object"},
                temperature=0.2,
                messages=[
                    {"role": "system", "content": "Generate fair, role-specific technical interview questions based on documented evidence. Return JSON: {\"questions\":[{\"category\",\"question\",\"rationale\"}]}"},
                    {"role": "user", "content": json.dumps(payload)}
                ],
            )
            data = json.loads(resp.choices[0].message.content or "{}")
            qs = data.get("questions")
            if isinstance(qs, list) and qs:
                clean=[]
                for q in qs[:10]:
                    if isinstance(q, dict) and q.get("question"):
                        clean.append({"category": q.get("category","technical"), "question": q["question"], "rationale": q.get("rationale","")})
                if clean:
                    return clean
        if provider == "gemini" and settings.gemini_api_key:
            import google.generativeai as genai
            genai.configure(api_key=settings.gemini_api_key)
            model = genai.GenerativeModel(settings.llm_model or "gemini-1.5-flash")
            resp = model.generate_content("Return JSON only: {\"questions\":[{\"category\",\"question\",\"rationale\"}]}\n" + json.dumps(payload))
            text = (resp.text or "").strip()
            start=text.find("{"); end=text.rfind("}")
            if start!=-1 and end!=-1:
                data = json.loads(text[start:end+1])
                qs = data.get("questions")
                if isinstance(qs, list) and qs:
                    return [{"category":q.get("category","technical"),"question":q.get("question",""),"rationale":q.get("rationale","")} for q in qs if isinstance(q, dict) and q.get("question")][:10]
    except Exception:
        pass
    return _fallback_questions(job_title, required_skills, extracted, match)


def _score_answer(answer: str, question: str, required_skills: List[str]) -> Dict[str, Any]:
    a = (answer or "").strip()
    q = (question or "").lower()
    words = re.findall(r"[a-zA-Z0-9+#.]+", a.lower())
    length_score = min(4.0, len(words) / 18.0)  # up to 4 points for substance
    # relevance: overlap with question/skills
    skill_hits = 0
    for s in (required_skills or []):
        s2 = s.lower().strip()
        if s2 and re.search(r"(?<![a-z0-9])" + re.escape(s2) + r"(?![a-z0-9])", a.lower()):
            skill_hits += 1
    relevance_score = min(3.0, skill_hits * 0.8)
    q_terms = [t for t in re.findall(r"[a-zA-Z0-9+#.]+", q) if len(t) > 3]
    overlap = len(set(words) & set(q_terms))
    relevance_score = min(3.0, relevance_score + min(1.5, overlap / 8.0))
    # clarity/structure signals
    clarity = 0.0
    if len(words) >= 25:
        clarity += 1.0
    if re.search(r"\b(example|for example|when i|i built|i used|we built|result|impact|because|so that)\b", a.lower()):
        clarity += 1.2
    if re.search(r"\d+%?|\b(ms|users|seconds|minutes|requests|students|team)\b", a.lower()):
        clarity += 0.8
    clarity = min(3.0, clarity)
    total = max(0.0, min(10.0, round(length_score + relevance_score + clarity, 1)))
    feedback = []
    if len(words) < 20:
        feedback.append("Give a more detailed answer with a concrete example.")
    if skill_hits == 0 and required_skills:
        feedback.append("Mention the relevant skill/technology and how you used it.")
    if not re.search(r"\b(example|result|impact)\b", a.lower()):
        feedback.append("Add an example and the result/impact.")
    if not feedback:
        feedback.append("Good answer with relevant detail.")
    return {"score_out_of_10": total, "feedback": " ".join(feedback)}


def _next_fallback_question(job_title: str, required_skills: List[str], history: List[Dict[str, str]], missing: List[str]) -> str:
    asked = " ".join([m.get("content","") for m in history if m.get("role") == "assistant"]).lower()
    skills = required_skills or ["the role"]
    candidates = [
        f"Tell me about a project you built that is most relevant to {job_title}. What problem did it solve and what was your role?",
        f"How would you use {skills[0]} in a real {job_title} task? Walk me through your approach.",
        f"Can you describe a challenging bug or issue you solved? What steps did you take to debug it?",
        f"Which of these skills do you know best: {', '.join(skills[:4])}? Give a practical example.",
        f"How do you make sure your work is reliable and easy for others to understand?",
    ]
    for c in candidates:
        key = c[:35].lower()
        if key not in asked:
            return c
    if missing:
        return f"I see limited evidence for {missing[0]}. Can you explain your experience with it or how you would learn it quickly?"
    return "Do you have any questions about the role, or is there something important from your CV you want to highlight?"


async def next_interview_turn(
    job_title: str,
    required_skills: List[str],
    extracted: Dict[str, Any],
    match: Dict[str, Any],
    history: List[Dict[str, str]],
    answer: str,
    timed_out: bool = False,
    time_limit_seconds: int = 15,
) -> Dict[str, Any]:
    """Return evaluation of latest answer + next question or final result. Score is out of 10."""
    total_questions = 5
    # history contains assistant questions and user answers in order
    user_answers = [m for m in history if m.get("role") == "user"]
    assistant_qs = [m for m in history if m.get("role") == "assistant"]
    last_question = assistant_qs[-1]["content"] if assistant_qs else f"Tell me about yourself and your fit for {job_title}."

    if timed_out:
        eval_result = {
            "score_out_of_10": 0.0,
            "feedback": f"Time expired — the {time_limit_seconds}-second answer limit was reached. No points awarded.",
        }
    else:
        eval_result = _score_answer(answer, last_question, required_skills)
    # collect per-answer scores from history metadata if present
    prev_scores = []
    for m in history:
        if m.get("role") == "user" and isinstance(m.get("score"), (int, float)):
            prev_scores.append(float(m["score"]))
    prev_scores.append(float(eval_result["score_out_of_10"]))
    running = round(sum(prev_scores) / len(prev_scores), 1)

    # determine if done
    # after receiving answer to question N, if N >= total_questions => finish
    answered_count = len(user_answers) + 1  # including current
    done = answered_count >= total_questions

    provider = (settings.llm_provider or "openai").lower()
    llm_result = None
    try:
        if not timed_out and provider == "openai" and settings.openai_api_key and not settings.openai_api_key.startswith("sk-dummy"):
            from openai import OpenAI
            client = OpenAI(api_key=settings.openai_api_key)
            sys = (
                "You are an AI interviewer. Conduct a fair, role-specific interview one question at a time. "
                "Evaluate the candidate's latest answer based on evidence and clarity. "
                "Return JSON only with keys: evaluation (string), next_question (string), answer_score_out_of_10 (number 0-10). "
                "If the interview should end, set next_question to empty string."
            )
            user = json.dumps({
                "job_title": job_title,
                "required_skills": required_skills,
                "candidate_evidence": {
                    "skills": (extracted or {}).get("skills", [])[:20],
                    "projects": (extracted or {}).get("projects", [])[:5],
                    "match_missing": (match or {}).get("missing", []),
                },
                "history": history[-10:],
                "latest_answer": answer,
                "answered_count": answered_count,
                "total_questions": total_questions,
                "instruction": "Ask the next best single question. Keep it specific and practical."
            })
            resp = client.chat.completions.create(
                model=settings.llm_model,
                response_format={"type": "json_object"},
                temperature=0.2,
                messages=[{"role":"system","content":sys},{"role":"user","content":user}],
            )
            data = json.loads(resp.choices[0].message.content or "{}")
            if isinstance(data, dict):
                llm_result = data
        elif not timed_out and provider == "gemini" and settings.gemini_api_key:
            import google.generativeai as genai
            genai.configure(api_key=settings.gemini_api_key)
            model = genai.GenerativeModel(settings.llm_model or "gemini-1.5-flash")
            resp = model.generate_content("Return JSON only with keys evaluation,next_question,answer_score_out_of_10. " + json.dumps({
                "job_title": job_title, "required_skills": required_skills, "history": history[-10:], "latest_answer": answer,
                "answered_count": answered_count, "total_questions": total_questions
            }))
            text = (resp.text or "").strip()
            s=text.find("{"); e=text.rfind("}")
            if s!=-1 and e!=-1:
                llm_result = json.loads(text[s:e+1])
    except Exception:
        llm_result = None

    if llm_result:
        eval_result["feedback"] = llm_result.get("evaluation") or eval_result["feedback"]
        try:
            s = float(llm_result.get("answer_score_out_of_10", eval_result["score_out_of_10"]))
            eval_result["score_out_of_10"] = max(0.0, min(10.0, round(s,1)))
            prev_scores[-1] = eval_result["score_out_of_10"]
            running = round(sum(prev_scores) / len(prev_scores), 1)
        except Exception:
            pass
        next_q = (llm_result.get("next_question") or "").strip()
    else:
        next_q = "" if done else _next_fallback_question(job_title, required_skills, history + [{"role":"user","content":answer}], (match or {}).get("missing", []))

    if done:
        passed = running >= 8.0
        return {
            "done": True,
            "evaluation": eval_result["feedback"],
            "answer_score_out_of_10": eval_result["score_out_of_10"],
            "score_out_of_10": running,
            "passed": passed,
            "pass_rule": "Minimum 8/10 required to pass the interview.",
            "summary": (
                f"Interview completed. Final score: {running}/10. "
                + ("Passed (meets the minimum 8/10 requirement)." if passed else "Did not pass (minimum 8/10 required).")
            ),
            "strengths": ["Clear communication" ] if running >= 7 else ["Participated in the interview"],
            "improvements": ([] if passed else ["Provide more specific examples, measurable impact, and deeper technical detail to reach 8/10+."]),
            "question_number": answered_count,
            "total_questions": total_questions,
            "timed_out": timed_out,
            "time_limit_seconds": time_limit_seconds,
        }

    return {
        "done": False,
        "evaluation": eval_result["feedback"],
        "answer_score_out_of_10": eval_result["score_out_of_10"],
        "score_out_of_10": running,
        "next_question": next_q or _next_fallback_question(job_title, required_skills, history + [{"role":"user","content":answer}], (match or {}).get("missing", [])),
        "question_number": answered_count + 1,
        "total_questions": total_questions,
        "pass_rule": "Minimum 8/10 required to pass the interview.",
        "timed_out": timed_out,
        "time_limit_seconds": time_limit_seconds,
    }


def first_interview_question(job_title: str, required_skills: List[str], extracted: Dict[str, Any]) -> str:
    projects = (extracted or {}).get("projects") or []
    if projects:
        return f"Welcome. Let's start the interview for {job_title}. Walk me through the most relevant project on your CV and your specific contribution."
    if required_skills:
        return f"Welcome. Let's start the interview for {job_title}. Can you explain your hands-on experience with {required_skills[0]} with a real example?"
    return f"Welcome. Let's start the interview for {job_title}. Tell me about your background and why you're a good fit for this role."
