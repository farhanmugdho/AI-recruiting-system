import httpx
from typing import Dict, Any, List


async def analyze_github(github_url: str) -> Dict[str, Any]:
    """Fetch public GitHub profile/repo evidence. Uses public API; optional token can raise rate limits."""
    url = (github_url or "").strip()
    if not url:
        return {"provided": False, "evidence": [], "summary": "No GitHub URL provided."}

    username = url.rstrip('/').split('/')[-1]
    if not username or 'github.com' not in url.lower():
        # maybe they passed username directly
        if '/' not in url and len(url) <= 39:
            username = url
        else:
            return {"provided": True, "error": "Could not parse GitHub username from URL.", "evidence": []}

    api = f"https://api.github.com/users/{username}"
    repos_api = f"https://api.github.com/users/{username}/repos?per_page=10&sort=updated"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "AI-Recruitment-System"}
    # token optionally read from env by caller; keep simple here
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            u = await client.get(api, headers=headers)
            if u.status_code != 200:
                return {"provided": True, "username": username, "error": f"GitHub API returned {u.status_code}.", "evidence": []}
            user = u.json()
            r = await client.get(repos_api, headers=headers)
            repos = r.json() if r.status_code == 200 and isinstance(r.json(), list) else []

        languages = {}
        evidence = []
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

        return {
            "provided": True,
            "username": username,
            "profile": {
                "name": user.get("name"),
                "bio": (user.get("bio") or "")[:300],
                "public_repos": user.get("public_repos"),
                "followers": user.get("followers"),
                "profile_url": user.get("html_url"),
            },
            "languages": languages,
            "evidence": evidence,
            "summary": f"Found {len(evidence)} recent public repos for {username}." if evidence else f"GitHub profile found for {username}, but no recent public repos were returned."
        }
    except Exception as e:
        return {"provided": True, "username": username, "error": f"GitHub lookup failed: {e}", "evidence": []}
