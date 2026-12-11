# Sondhan

**Skill-first hiring.** Sondhan (Bangla: সন্ধান, "search") is a Django job portal where employers post jobs and review
applicants, and job seekers search and apply.

## Features

1. Skill-match score on the employer's applicant list (applicants sorted best first).
2. Email to the applicant when the employer accepts or rejects.
3. Employer analytics page (applications per job, pending / accepted / rejected).
4. Password validators and input checks on login and registration, with tests.
5. Bangla (bn) translation of the main screens.

## Run it (Windows, Mac or Linux, Python 3.12 or newer)

```
python -m venv venv
venv\Scripts\activate            (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
copy .env.sample .env            (Linux/Mac: cp .env.sample .env)
python manage.py migrate
python manage.py setup_demo
python manage.py runserver
```

Open http://127.0.0.1:8000/en/ (Bangla: /bn/). Step by step for beginners: [docs/RUN-ON-WINDOWS.md](docs/RUN-ON-WINDOWS.md).

**Local demo logins** (local use only, never on a shared or hosted site): password `password` for all.
`admin@example.com` (admin and employer), `employer@example.com`, `rahim@example.com`, `sultana@example.com`, `karim@example.com`, plus five more job seekers (`nusrat`, `tanvir`, `mitu`, `arif`, `farzana` at `example.com`).
The login field is the email address. The admin site is at `/admin/`.

## Tests

```
python manage.py test
```

Results and test cases: [docs/TEST-PLAN.md](docs/TEST-PLAN.md).

## Project structure

```
sondhan/
├── jobs/            Django project: settings (jobs/settings.py) and root URLs (jobs/urls.py)
├── jobsapp/         main app: jobs, companies, applications, favourites, skill matching
│   ├── models.py    Company, Job, Applicant, Favorite
│   ├── matching.py  skill-match score and applicant ranking
│   ├── views/       home.py (home, search, job pages, apply), employer.py, employee.py, company.py
│   └── management/commands/   setup_demo and seed commands
├── accounts/        custom user model, login and registration
├── resume_cv/       resume builder and its templates
├── categories/, tags/   job categories and tags
├── templates/       HTML templates (base.html is the navbar/footer shell on every page)
├── static/          CSS (css/custom.css holds our styles and --sd-* tokens), JS, images, fonts
├── locale/bn/       Bangla translations (.po source, .mo compiled)
├── tests/           the test suite run by `python manage.py test`
├── docs/            ARCHITECTURE.md, DESIGN.md, RUN-ON-WINDOWS.md, TEST-PLAN.md, DEPLOY-FREE.md
└── utils/           small shared helpers
```

## Exploring the code

Start from the page you want to change, then follow its URL in `jobsapp/urls.py` (or `accounts/urls.py`) to the view:

| I want to change... | Look in |
|---|---|
| homepage, job search/list/detail, applying for a job | `jobsapp/views/home.py`, `templates/home.html`, `templates/jobs/` |
| employer dashboard, posting a job, applicants, analytics | `jobsapp/views/employer.py`, `templates/jobs/employer/` |
| job-seeker applications, favourites, profile | `jobsapp/views/employee.py`, `templates/jobs/employee/` |
| companies | `jobsapp/views/company.py`, `templates/jobs/company/` |
| skill-match score | `jobsapp/matching.py` |
| login, registration, users | `accounts/models.py`, `accounts/views.py`, `accounts/forms.py` |
| resume builder | `resume_cv/`, `templates/resumes/` |
| navbar, footer, page shell | `templates/base.html` |
| colours and styles | `static/css/custom.css` (see [docs/DESIGN.md](docs/DESIGN.md)) |
| Bangla wording | `locale/bn/LC_MESSAGES/django.po`, plus `{% trans %}` tags in templates |
| demo data | `jobsapp/management/commands/setup_demo.py` |
| settings and secrets | `jobs/settings.py`, `.env` (from `.env.sample`) |
| how the project is built / how it looks | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/DESIGN.md](docs/DESIGN.md) |

## Other documents

- [AGENTS.md](AGENTS.md): rules for anyone changing the project. [TODO.md](TODO.md): prioritised work left.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how it is built. [docs/DESIGN.md](docs/DESIGN.md): how it looks.
- [PRODUCT.md](PRODUCT.md): users, purpose, tone.
- [docs/DEPLOY-FREE.md](docs/DEPLOY-FREE.md): optional free hosting on PythonAnywhere (not yet dry-run).

## Files you can ignore

`requirements.txt` is the only requirements file to use. `Dockerfile*`, `docker-compose*.yml`, `deployment/nginx`,
`Procfile*`, `runtime.txt`, `Makefile` and `entrypoint*.sh` are deployment files that are **not yet working or verified** (see `TODO.md`, deployment items). They are not needed to
run the project on a laptop.

Removed from the upstream project: Elasticsearch search, Prometheus metrics, GraphQL, OAuth2 server, and the
PDF resume download is currently unavailable (WeasyPrint is not installed; fix tracked in `TODO.md`).
