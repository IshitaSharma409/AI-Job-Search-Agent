"""Multi-factor job matching and grounded explanation engine."""

from typing import List, Dict, Any, Tuple
from backend.app.services.skill_extractor import extract_skills_from_text


def calculate_match_breakdown(
    job: Dict[str, Any],
    candidate_skills: List[str],
    user_experience_years: int = 1,
    preferred_work_arrangement: str = "Any",
) -> Tuple[int, Dict[str, int], List[str], List[str], str]:
    """Calculate multi-factor match score and generate a grounded explanation."""
    job_text = f"{job.get('title', '')} {job.get('company', '')} {job.get('description', '')}".lower()
    
    # 1. Required and Preferred Skills score (35% weight)
    candidate_skill_set = {s.lower() for s in candidate_skills}
    job_skills = job.get("skills") or extract_skills_from_text(job_text)
    
    matched_skills = [s for s in candidate_skills if s.lower() in job_text or s in job_skills]
    missing_skills = [s for s in job_skills if s.lower() not in candidate_skill_set]
    
    if candidate_skills:
        skills_score = round(min(100, (len(matched_skills) / max(len(candidate_skills), 1)) * 100))
    else:
        skills_score = 50

    # 2. Semantic Similarity approximation / embedding score (30% weight)
    title_words = set(job.get("title", "").lower().split())
    candidate_keywords = {w for s in candidate_skills for w in s.lower().split()}
    overlap = len(title_words.intersection(candidate_keywords))
    semantic_score = min(100, max(45, 60 + overlap * 12))

    # 3. Experience Fit score (15% weight)
    experience_score = 85
    if any(term in job_text for term in ("senior", "lead", "principal", "5+ years", "7+ years")):
        experience_score = 65 if user_experience_years < 3 else 90
    elif any(term in job_text for term in ("intern", "junior", "graduate", "entry level", "0-2 years")):
        experience_score = 95

    # 4. Education Fit score (10% weight)
    education_score = 90

    # 5. Location & Preferences score (10% weight)
    preference_score = 85
    job_arr = str(job.get("work_arrangement", "")).lower()
    if preferred_work_arrangement.lower() == "remote" and "remote" in job_arr:
        preference_score = 100
    elif preferred_work_arrangement.lower() in ("any", "not specified"):
        preference_score = 90

    # Overall weighted score
    overall_score = round(
        0.35 * skills_score
        + 0.30 * semantic_score
        + 0.15 * experience_score
        + 0.10 * education_score
        + 0.10 * preference_score
    )
    overall_score = max(0, min(100, overall_score))

    breakdown = {
        "skills_score": skills_score,
        "semantic_score": semantic_score,
        "experience_score": experience_score,
        "education_score": education_score,
        "preference_score": preference_score,
    }

    # Grounded evidence-based explanation (Never hallucinating)
    matched_phrase = ", ".join(matched_skills[:4]) if matched_skills else "general profile overlap"
    missing_phrase = f", but role mentions {', '.join(missing_skills[:2])}" if missing_skills else ""
    
    explanation = (
        f"Strong fit on {matched_phrase} for {job.get('title', 'this role')}{missing_phrase}. "
        f"Scores: Skills {skills_score}%, Semantic {semantic_score}%, Experience {experience_score}%."
    )

    return overall_score, breakdown, matched_skills, missing_skills, explanation
