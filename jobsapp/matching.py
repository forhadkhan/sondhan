"""Skill matching between a job and a job seeker.

Pure Python, no machine learning library. A job lists the skills it needs (its tags). A job seeker lists
their own skills as comma separated text on their profile. The score is the share of the required skills
the person has: matched / required, as a whole percentage. Comparison ignores case and extra spaces.
"""

MAX_SKILLS = 30

# One shared normaliser for both sides: common aliases collapse to one token,
# so "React.js" on a profile still matches a "react" tag.
SKILL_ALIASES = {
    "js": "javascript",
    "react.js": "react",
    "reactjs": "react",
    "node.js": "nodejs",
    "nodejs": "nodejs",
    "node": "nodejs",
    "py": "python",
    "html5": "html",
    "css3": "css",
    "postgres": "postgresql",
    "postgresql": "postgresql",
    "ms excel": "excel",
    "microsoft excel": "excel",
    "powerbi": "power bi",
    "ui/ux": "ui design",
    "ui ux": "ui design",
}


def normalise_skill(name):
    token = " ".join(str(name or "").strip().lower().split())
    return SKILL_ALIASES.get(token, token)


def parse_skills(text):
    """Turn "Python, django ,SQL" into {"python", "django", "sql"}."""
    if not text:
        return set()
    skills = {normalise_skill(part) for part in str(text).replace(";", ",").split(",")}
    skills.discard("")
    return set(sorted(skills)[:MAX_SKILLS])


def skill_match(required, have):
    """Return (percent, matched, missing).

    required and have are iterables of skill names. percent is None when the job lists no skills, because
    a score would mean nothing then. matched and missing are sorted lists of lower-case names.
    """
    required = {normalise_skill(name) for name in required if name and name.strip()}
    have = {normalise_skill(name) for name in have if name and name.strip()}
    if not required:
        return None, [], []
    matched = sorted(required & have)
    missing = sorted(required - have)
    return round(100 * len(matched) / len(required)), matched, missing


def rank_applicants(applicants, job):
    """Attach match_percent, matched_skills and missing_skills to each applicant and sort best first.

    applicants is any iterable of Applicant objects for the given job. Applicants with no score (the job lists no
    skills) keep their original order. The sort is stable, so equal scores stay in application order.
    """
    required = [tag.name for tag in job.tags.all()]
    must_have = [tag.name for tag in job.must_have_tags.all()] if hasattr(job, "must_have_tags") else []
    ranked = []
    for applicant in applicants:
        have = parse_skills(applicant.user.skills)
        percent, matched, missing = skill_match(required, have)
        applicant.match_percent = percent
        applicant.matched_skills = matched
        applicant.missing_skills = missing
        # Must-have skills outrank the overall score: a candidate missing a
        # must-have sorts below one who has them all.
        m_percent, m_matched, m_missing = skill_match(must_have, have)
        applicant.must_have_percent = m_percent
        applicant.must_have_matched = m_matched
        applicant.must_have_missing = m_missing
        # Years-of-experience flag (None = not assessed on either side).
        min_years = getattr(job, "min_years_experience", None)
        user_years = getattr(applicant.user, "years_experience", None)
        applicant.meets_min_experience = None
        if min_years is not None and user_years is not None:
            applicant.meets_min_experience = user_years >= min_years
        ranked.append(applicant)

    def sort_key(applicant):
        return (
            applicant.must_have_percent if applicant.must_have_percent is not None else -1,
            applicant.match_percent if applicant.match_percent is not None else -1,
        )

    ranked.sort(key=sort_key, reverse=True)
    return ranked


def match_for_user(job, user):
    """(percent, matched, missing) for one seeker profile against one job."""
    required = [tag.name for tag in job.tags.all()]
    return skill_match(required, parse_skills(getattr(user, "skills", "")))
