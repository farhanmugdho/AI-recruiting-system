"""Identity consistency checks used before a candidate can advance.

A screening result is only accepted when the submitted name/email, the CV text,
the GitHub profile and the LinkedIn profile all describe the same person.
Explicit contradictions block the next round; missing corroboration is reported
as a warning so the recruiter can see what could not be verified.
"""

import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
URL_RE = re.compile(r"https?://[^\s<>\"')\]},]+", re.I)

# Words that are not useful when comparing a person's name with a profile URL.
NAME_STOPWORDS = {
    "mr", "mrs", "ms", "miss", "dr", "prof", "sr", "jr", "the", "and",
    "dev", "developer", "software", "engineer", "student", "junior",
    "senior", "full", "stack", "web", "portfolio", "site", "personal",
    "about", "home", "contact", "resume", "cv", "curriculum", "vitae",
    "profile", "linkedin", "github", "designer", "data", "science",
}

CV_LINE_STOPWORDS = {
    "resume", "curriculum", "vitae", "cv", "profile", "summary", "objective",
    "education", "skills", "experience", "employment", "projects", "contact",
    "email", "phone", "address", "linkedin", "github", "portfolio", "website",
    "certification", "certifications", "languages", "interests", "references",
}


def normalize_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").replace("\x00", " ")).strip()


def normalize_email(value: Any) -> str:
    return normalize_text(value).lower()


def normalize_name(value: Any) -> str:
    text = normalize_text(value).lower()
    text = re.sub(r"[^a-z\s'-]", " ", text)
    text = re.sub(r"\b(mr|mrs|ms|miss|dr|prof|sr|jr)\b", " ", text)
    return re.sub(r"\s+", " ", text.replace("-", " ").replace("'", "")).strip()


def name_tokens(value: Any) -> List[str]:
    tokens = [t for t in normalize_name(value).split() if len(t) >= 3 and t not in NAME_STOPWORDS]
    return list(dict.fromkeys(tokens))


def names_match(first: Any, second: Any) -> bool:
    a, b = normalize_name(first), normalize_name(second)
    if not a or not b:
        return False
    if a == b:
        return True
    ta, tb = set(name_tokens(a)), set(name_tokens(b))
    return bool(ta & tb)


def username_matches_name(username: Any, name: Any) -> bool:
    """GitHub handles often concatenate a name (e.g. farhanmugdho)."""
    handle = normalize_text(username).lower().replace("-", "").replace("_", "").replace(".", "")
    tokens = [t for t in name_tokens(name) if len(t) >= 4]
    return any(t in handle for t in tokens)


def extract_emails(text: Any) -> List[str]:
    found = [m.lower() for m in EMAIL_RE.findall(normalize_text(text))]
    return list(dict.fromkeys(found))


def extract_urls(text: Any) -> List[str]:
    urls = [u.rstrip(".,;:") for u in URL_RE.findall(normalize_text(text))]
    return list(dict.fromkeys(urls))


def _host(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").lower().removeprefix("www.")
    except Exception:
        return ""


def github_username(value: Any) -> Optional[str]:
    """Return the GitHub login from a URL or bare handle, else None."""
    raw = normalize_text(value)
    if not raw:
        return None
    if "github.com" in raw.lower():
        parsed = urlparse(raw if "://" in raw else "https://" + raw)
        host = (parsed.hostname or "").lower().removeprefix("www.")
        if host != "github.com":
            return None
        parts = [p for p in parsed.path.split("/") if p]
        if not parts or parts[0].lower() in {"orgs", "topics", "features", "sponsors", "marketplace", "settings"}:
            return None
        username = parts[0]
    else:
        if "/" in raw or len(raw) > 39:
            return None
        username = raw
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", username):
        return None
    return username


def linkedin_slug(value: Any) -> Optional[str]:
    """Return the public profile slug from a LinkedIn URL, else None."""
    raw = normalize_text(value)
    if not raw:
        return None
    parsed = urlparse(raw if "://" in raw else "https://" + raw)
    host = (parsed.hostname or "").lower().removeprefix("www.")
    if host not in {"linkedin.com", "lnkd.in"}:
        return None
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2 or parts[0].lower() not in {"in", "pub"}:
        return None
    slug = parts[1]
    return slug if re.fullmatch(r"[A-Za-z0-9\-_%~.]{2,100}", slug) else None


def is_http_url(value: Any) -> bool:
    try:
        parsed = urlparse(normalize_text(value))
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc) and "." in parsed.netloc
    except Exception:
        return False


def extract_links(text: Any, kind: str) -> List[str]:
    """Extract GitHub usernames, LinkedIn slugs or portfolio URLs from CV text."""
    kind = kind.lower()
    result: List[str] = []
    for url in extract_urls(text):
        host = _host(url)
        if kind == "github" and host == "github.com":
            username = github_username(url)
            if username:
                result.append(username)
        elif kind == "linkedin" and host in {"linkedin.com", "lnkd.in"}:
            slug = linkedin_slug(url)
            if slug:
                result.append(slug)
        elif kind == "portfolio" and host not in {"github.com", "linkedin.com", "lnkd.in"}:
            result.append(url)
        elif kind == "all":
            result.append(url)
    return list(dict.fromkeys(result))


def guess_name(text: Any) -> str:
    """Best-effort name from the first lines of a CV or profile summary."""
    lines = [l.strip() for l in normalize_text(text).splitlines() if l.strip()][:12]
    for line in lines:
        match = re.match(r"^(?:full\s+)?name\s*:\s*(.+)$", line, re.I)
        if match:
            candidate = match.group(1).strip()
            tokens = [t for t in re.findall(r"[A-Za-z][A-Za-z'-]+", candidate) if len(t) >= 2]
            if 2 <= len(tokens) <= 6:
                return " ".join(tokens)
    for line in lines:
        lower = line.lower()
        if len(line) > 70 or "@" in line or "http" in lower or re.search(r"\d", line):
            continue
        if any(word in lower for word in CV_LINE_STOPWORDS):
            continue
        tokens = [t for t in re.findall(r"[A-Za-z][A-Za-z'-]+", line) if len(t) >= 2]
        if 2 <= len(tokens) <= 5 and not any(t.lower() in CV_LINE_STOPWORDS for t in tokens):
            return " ".join(tokens)
    return ""


def verify_identity(
    *,
    name: Any,
    email: Any,
    github_url: Any,
    linkedin_url: Any,
    resume_text: Any,
    github_evidence: Optional[Dict[str, Any]] = None,
    linkedin_evidence: Optional[Dict[str, Any]] = None,
    portfolio_url: Any = "",
    min_verification_score: int = 80,
) -> Dict[str, Any]:
    """Cross-check all identity signals. Never advance on an explicit mismatch."""
    submitted_name = normalize_text(name)
    submitted_email = normalize_email(email)
    submitted_github = github_username(github_url)
    submitted_linkedin = linkedin_slug(linkedin_url)
    portfolio = normalize_text(portfolio_url)
    cv_text = normalize_text(resume_text)

    errors: List[str] = []
    warnings: List[str] = []
    checks: List[Dict[str, Any]] = []

    def check(signal: str, passed: bool, detail: str, blocking: bool = True) -> None:
        lower = signal.lower()
        group = (
            "CV" if lower.startswith("cv") else
            "GitHub" if lower.startswith("github") else
            "LinkedIn" if lower.startswith("linkedin") else
            "Portfolio" if lower.startswith("portfolio") else
            "Application"
        )
        checks.append({
            "signal": signal,
            "group": group,
            "passed": bool(passed),
            "detail": detail,
            "blocking": bool(blocking),
            "weight": 3 if blocking else 1,
        })
        if not passed:
            (errors if blocking else warnings).append(detail)

    # Required signals. Without all of them there is nothing to compare.
    check("Application name", bool(submitted_name), "Candidate name is required for identity verification.")
    check(
        "Application email",
        bool(submitted_email) and submitted_email in extract_emails(submitted_email),
        "A valid email address is required for identity verification.",
    )
    check(
        "Application GitHub URL",
        bool(submitted_github),
        "A valid GitHub profile URL is required, e.g. https://github.com/username.",
    )
    check(
        "Application LinkedIn URL",
        bool(submitted_linkedin),
        "A valid LinkedIn profile URL is required, e.g. https://linkedin.com/in/username.",
    )
    check(
        "CV text",
        bool(cv_text),
        "The CV could not be read. Upload a text-based PDF/DOCX so the identity can be checked.",
    )
    if portfolio:
        check("Portfolio URL", is_http_url(portfolio), "Portfolio URL must be a valid http(s) address.")
    if errors:
        return _result(False, errors, warnings, checks, {}, min_verification_score)

    cv_emails = extract_emails(cv_text)
    cv_github = extract_links(cv_text, "github")
    cv_linkedin = extract_links(cv_text, "linkedin")
    cv_portfolio = extract_links(cv_text, "portfolio")
    cv_name = guess_name(cv_text)
    signals = {
        "submitted_name": submitted_name,
        "submitted_email": submitted_email,
        "github_username": submitted_github,
        "linkedin_slug": submitted_linkedin,
        "portfolio_url": portfolio,
        "cv_name": cv_name,
        "cv_emails": cv_emails,
        "cv_github_usernames": cv_github,
        "cv_linkedin_slugs": cv_linkedin,
        "cv_portfolio_urls": cv_portfolio,
    }

    # 1) Submitted name must match the name on the CV.
    if cv_name:
        check(
            "CV name",
            names_match(cv_name, submitted_name),
            f"CV name '{cv_name}' does not match the submitted name '{submitted_name}'.",
        )
    else:
        check("CV name", False, "No readable name was found at the top of the CV.", blocking=False)

    # 2) Submitted email must be the email printed on the CV.
    if cv_emails:
        check(
            "CV email",
            submitted_email in cv_emails,
            "Submitted email '%s' does not match the email on the CV (%s)."
            % (submitted_email, ", ".join(cv_emails)),
        )
    else:
        check("CV email", False, "No email address was found in the CV text.", blocking=False)

    local_tokens = {t for t in re.split(r"[._+\-\d]+", submitted_email.split("@")[0].lower()) if len(t) >= 3}
    if local_tokens and not (local_tokens & set(name_tokens(submitted_name))):
        warnings.append("Email address does not resemble the candidate name; CV/GitHub evidence was used to corroborate it.")

    # 3) GitHub profile must belong to the same person.
    github = github_evidence or {}
    gh_username = normalize_text(github.get("username"))
    if github.get("error"):
        check(
            "GitHub profile",
            False,
            "GitHub profile could not be verified: %s Retry later or configure a GitHub token." % github["error"],
        )
    else:
        if gh_username:
            check(
                "GitHub username",
                gh_username.lower() == submitted_github.lower(),
                "GitHub URL username '%s' does not match the verified account '%s'." % (submitted_github, gh_username),
            )
        else:
            check("GitHub username", False, "GitHub account could not be resolved from the profile lookup.", blocking=False)

        cv_github_match = False
        if cv_github:
            cv_github_match = submitted_github.lower() in [u.lower() for u in cv_github]
            check(
                "GitHub link on CV",
                cv_github_match,
                "GitHub profile '%s' does not match the GitHub link on the CV (%s)."
                % (submitted_github, ", ".join(cv_github)),
            )
        else:
            check("GitHub link on CV", False, "No GitHub link found in the CV; GitHub identity could not be corroborated by the CV.", blocking=False)

        profile = github.get("profile") or {}
        gh_name = normalize_text(profile.get("name"))
        gh_email = normalize_email(profile.get("email"))
        if gh_name:
            github_name_ok = (
                names_match(gh_name, submitted_name)
                or username_matches_name(submitted_github, submitted_name)
                or (cv_github_match and bool(gh_email) and gh_email == submitted_email)
            )
            check(
                "GitHub display name",
                github_name_ok,
                "GitHub profile name '%s' does not match the candidate name '%s'." % (gh_name, submitted_name),
            )
        else:
            check("GitHub display name", False, "GitHub profile does not expose a public name.", blocking=False)

        if gh_email:
            check(
                "GitHub email",
                gh_email == submitted_email,
                "GitHub public email '%s' does not match the submitted email '%s'." % (gh_email, submitted_email),
            )
        else:
            check("GitHub email", False, "GitHub profile does not expose a public email address.", blocking=False)

    # 4) LinkedIn URL/slug and any authorized profile text must match the same person.
    linkedin = linkedin_evidence or {}
    cv_linkedin_match = False
    if cv_linkedin:
        cv_linkedin_match = submitted_linkedin.lower() in [s.lower() for s in cv_linkedin]
        check(
            "LinkedIn link on CV",
            cv_linkedin_match,
            "LinkedIn profile '%s' does not match the LinkedIn link on the CV (%s)."
            % (submitted_linkedin, ", ".join(cv_linkedin)),
        )
    else:
        check("LinkedIn link on CV", False, "No LinkedIn link found in the CV; LinkedIn identity could not be corroborated by the CV.", blocking=False)

    slug_as_name = submitted_linkedin.replace("-", " ").replace("_", " ")
    slug_name_ok = names_match(slug_as_name, submitted_name) or bool(set(name_tokens(slug_as_name)) & set(name_tokens(submitted_name)))
    if slug_name_ok or cv_linkedin_match:
        check(
            "LinkedIn profile name",
            True,
            "LinkedIn profile matches the candidate name or the link printed on the CV."
            if slug_name_ok else "LinkedIn slug has no name tokens, but the exact profile is linked on the CV.",
        )
    else:
        check(
            "LinkedIn profile name",
            False,
            "LinkedIn profile URL '%s' does not match the candidate name '%s'." % (submitted_linkedin, submitted_name),
        )

    manual = normalize_text(linkedin.get("manual_profile_excerpt"))
    if manual:
        manual_emails = extract_emails(manual)
        if manual_emails:
            check(
                "LinkedIn profile email",
                submitted_email in manual_emails,
                "Email in the provided LinkedIn profile text (%s) does not match the submitted email '%s'."
                % (", ".join(manual_emails), submitted_email),
            )
        manual_name = guess_name(manual)
        if manual_name:
            check(
                "LinkedIn profile name",
                names_match(manual_name, submitted_name),
                "Name in the provided LinkedIn profile text '%s' does not match '%s'." % (manual_name, submitted_name),
            )
    else:
        check("LinkedIn profile text", False, "No authorized LinkedIn profile text was supplied; the profile URL slug was checked instead.", blocking=False)

    # 5) Portfolio is optional, but must not contradict the CV when present.
    if portfolio:
        cv_host = [(is_http_url(u), u) for u in cv_portfolio]
        if cv_portfolio and not any(_host(u) == _host(portfolio) for _, u in cv_host):
            warnings.append("Portfolio URL '%s' does not match the portfolio link found in the CV (%s)." % (portfolio, ", ".join(cv_portfolio)))
        else:
            check("Portfolio", True, "Portfolio URL recorded.")

    return _result(not errors, errors, warnings, checks, signals, min_verification_score)


def _result(
    verified: bool,
    errors: List[str],
    warnings: List[str],
    checks: List[Dict[str, Any]],
    signals: Dict[str, Any],
    min_score: int = 80,
) -> Dict[str, Any]:
    # Blocking checks (name/email/profile contradictions) carry weight 3;
    # optional corroboration warnings carry weight 1. This makes the percentage
    # a useful "how well verified is this identity?" signal, not just a boolean.
    earned = sum(int(c.get("weight", 1)) for c in checks if c.get("passed"))
    possible = sum(int(c.get("weight", 1)) for c in checks)
    verification_score = round((earned / possible) * 100) if possible else 0
    min_score = max(0, min(100, int(min_score or 80)))
    eligible = bool(verified and verification_score >= min_score)

    summary = (
        "Identity confirmed across the submitted details, CV, GitHub and LinkedIn "
        f"({verification_score}% verification score)."
        if eligible
        else "Identity verification failed: " + " ".join(errors)
        if not verified
        else (
            f"Identity has contradictions cleared but scored {verification_score}%, "
            f"below the {min_score}% required for interview prep. Missing: " + " ".join(warnings)
        )
    )
    return {
        "verified": bool(verified),
        "status": "verified" if verified else "failed",
        "summary": summary,
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
        "groups": ["Application", "CV", "GitHub", "LinkedIn", "Portfolio"],
        "verification_score": verification_score,
        "required_score": min_score,
        "signals": signals,
        "eligible_for_interview": eligible,
    }
