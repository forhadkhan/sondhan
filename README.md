# Sondhan

**Skill-first hiring.** Sondhan (Bangla: সন্ধান, "search") is a Django job portal where employers post jobs and review
applicants, and job seekers search and apply.

## Features

1. Skill-match score on the employer's applicant list (applicants sorted best first).
2. Email to the applicant when the employer accepts or rejects.
3. Employer analytics page (applications per job, pending / accepted / rejected).
4. Password validators and input checks on login and registration, with tests.
5. Bangla (bn) translation of the main screens.

## Run it (Windows, Mac or Linux, Python 3.11 or newer)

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
