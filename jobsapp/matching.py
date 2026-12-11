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
    ranked = []
    for applicant in applicants:
        percent, matched, missing = skill_match(required, parse_skills(applicant.user.skills))
        applicant.match_percent = percent
        applicant.matched_skills = matched
        applicant.missing_skills = missing
        ranked.append(applicant)
    ranked.sort(key=lambda a: -1 if a.match_percent is None else a.match_percent, reverse=True)
    return ranked


def match_for_user(job, user):
    """(percent, matched, missing) for one seeker profile against one job."""
    required = [tag.name for tag in job.tags.all()]
    return skill_match(required, parse_skills(getattr(user, "skills", "")))
