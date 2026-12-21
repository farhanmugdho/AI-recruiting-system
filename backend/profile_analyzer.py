from typing import Dict, Any

from .identity_verifier import extract_emails, guess_name, linkedin_slug


def analyze_profile(linkedin_url: str, manual_profile: str = "") -> Dict[str, Any]:
    """LinkedIn restricts automated scraping. Record authorized/user-provided info safely."""
    url = (linkedin_url or "").strip()
    manual = (manual_profile or "").strip()
    notes = []
    if url and "linkedin.com" not in url.lower():
        notes.append("Provided LinkedIn URL does not look like a linkedin.com profile link.")
    if url and not manual:
        notes.append("LinkedIn profile was provided as a URL only. Automated scraping is restricted; use authorized export or user-provided summary for verified analysis.")

    slug = linkedin_slug(url)
    return {
        "provided": bool(url or manual),
        "linkedin_url": url,
        "linkedin_slug": slug,
        "manual_profile_provided": bool(manual),
        "manual_profile_excerpt": manual[:2000],
        "detected_name": guess_name(manual) if manual else None,
        "detected_emails": extract_emails(manual) if manual else [],
        "evidence": ([{"type": "linkedin_url", "value": url}] if url else []) + ([{"type": "manual_profile", "value": "User-provided profile text supplied"}] if manual else []),
        "notes": notes,
        "summary": "LinkedIn evidence recorded. No automated scraping performed." if url else "No LinkedIn evidence provided."
    }
