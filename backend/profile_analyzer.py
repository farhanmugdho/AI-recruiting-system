from typing import Dict, Any


def analyze_profile(linkedin_url: str, manual_profile: str = "") -> Dict[str, Any]:
    """LinkedIn restricts automated scraping. This module records authorized/user-provided info safely."""
    url = (linkedin_url or "").strip()
    notes = []
    if url and "linkedin.com" not in url.lower():
        notes.append("Provided LinkedIn URL does not look like a linkedin.com profile link.")
    if url and not manual_profile:
        notes.append("LinkedIn profile was provided as a URL only. Automated scraping is restricted; use authorized export or user-provided summary for verified analysis.")
    return {
        "provided": bool(url or manual_profile),
        "linkedin_url": url,
        "manual_profile_provided": bool(manual_profile.strip()),
        "manual_profile_excerpt": (manual_profile or "")[:2000],
        "evidence": ([{"type": "linkedin_url", "value": url}] if url else []) + ([{"type": "manual_profile", "value": "User-provided profile text supplied"}] if manual_profile.strip() else []),
        "notes": notes,
        "summary": "LinkedIn evidence recorded. No automated scraping performed." if url else "No LinkedIn evidence provided."
    }
