import html
import os
import re
from typing import Dict, Any, List, Optional

import httpx

from .config import settings


def _headers(with_token: bool = True) -> Dict[str, str]:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "AI-Recruitment-System"}
    token = settings.github_token or os.environ.get("GITHUB_TOKEN", "")
    if with_token and token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _strip_tags(value: str) -> str:
    value = re.sub(r"<[^>]+>", " ", value)
    return html.unescape(re.sub(r"\s+", " ", value)).strip()


def _profile_from_html(page: str, username: str) -> Optional[Dict[str, Any]]:
    """Fallback identity signals when the REST API is rate-limited."""
    name = ""
    for pattern in (
        r'<span[^>]*itemprop="name"[^>]*>(.*?)</span>',
        r'<h1[^>]*class="[^"]*vcard-names[^"]*"[^>]*>.*?<span[^>]*>(.*?)</span>',
        r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"',
    ):
        match = re.search(pattern, page, re.I | re.S)
        if match:
            name = _strip_tags(match.group(1))
            if name:
                break
    email = ""
    match = re.search(r'mailto:([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})', page, re.I)
    if match:
        email = match.group(1).lower()
    bio = ""
    match = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]+)"', page, re.I)
    if match:
        bio = _strip_tags(match.group(1))[:300]
    if not (name or email or bio):
        return None
    return {
        "name": name or None,
        "email": email or None,
        "bio": bio,
        "login": username,
        "public_repos": None,
        "followers": None,
        "profile_url": f"https://github.com/{username}",
        "source": "public profile page",
    }


def _repo_evidence(repos: List[Dict[str, Any]]) -> tuple:
    languages: Dict[str, int] = {}
    evidence: List[Dict[str, Any]] = []
    for repo in repos[:10]:
        lang = repo.get("language")
        if lang:
            languages[lang] = languages.get(lang, 0) + 1
        evidence.append({
            "name": repo.get("name"),
            "description": (repo.get("description") or "")[:200],
            "language": lang,
            "stars": repo.get("stargazers_count", 0),
            "updated_at": repo.get("updated_at"),
            "url": repo.get("html_url"),
            "has_readme_signal": bool(repo.get("description")),
        })
    return languages, evidence


async def analyze_github(github_url: str) -> Dict[str, Any]:
    """Fetch public GitHub identity/repo evidence for cross-checking."""
    url = (github_url or "").strip()
    if not url:
        return {"provided": False, "evidence": [], "summary": "No GitHub URL provided."}

    username = url.rstrip("/").split("/")[-1]
    if not username or "github.com" not in url.lower():
        if "/" not in url and len(url) <= 39:
            username = url
        else:
            return {"provided": True, "error": "Could not parse GitHub username from URL.", "evidence": []}

    api = f"https://api.github.com/users/{username}"
    repos_api = f"https://api.github.com/users/{username}/repos?per_page=10&sort=updated"
    notes: List[str] = []
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            u = await client.get(api, headers=_headers())
            user = None
            if u.status_code == 200:
                user = u.json()
            else:
                page = await client.get(f"https://github.com/{username}", headers={"User-Agent": "AI-Recruitment-System"})
                if page.status_code == 200:
                    user = _profile_from_html(page.text, username)
                    if user:
                        notes.append("GitHub REST API was unavailable; identity checked using the public profile page.")

            if not user:
                return {
                    "provided": True,
                    "username": username,
                    "error": f"GitHub profile could not be verified (API status {u.status_code}).",
                    "evidence": [],
                }

            r = await client.get(repos_api, headers=_headers())
            if r.status_code == 200:
                raw_repos = r.json()
                repos = raw_repos if isinstance(raw_repos, list) else []
            else:
                repos = []
                notes.append(f"Recent repository list unavailable (GitHub API status {r.status_code}).")

        languages, evidence = _repo_evidence(repos)
        profile = {
            "name": user.get("name"),
            "email": user.get("email"),
            "login": user.get("login") or username,
            "bio": (user.get("bio") or "")[:300],
            "public_repos": user.get("public_repos"),
            "followers": user.get("followers"),
            "profile_url": user.get("html_url") or f"https://github.com/{username}",
            "source": user.get("source", "GitHub REST API"),
        }
        return {
            "provided": True,
            "username": username,
            "profile": profile,
            "languages": languages,
            "evidence": evidence,
            "notes": notes,
            "summary": (
                f"Found {len(evidence)} recent public repos for {username}."
                if evidence
                else f"GitHub profile found for {username}, but no recent public repos were returned."
            ),
        }
    except Exception as e:
        return {"provided": True, "username": username, "error": f"GitHub lookup failed: {e}", "evidence": []}
