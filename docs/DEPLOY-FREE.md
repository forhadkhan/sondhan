# Optional: put it online free on PythonAnywhere

This is optional. The project is complete when it runs on your laptop. Nothing here was done or tested: no account was created.
Limits below were read on PythonAnywhere's own pages on **2026-11-23** and can change, so check again before relying on them:
[Free accounts features](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/),
[pricing](https://www.pythonanywhere.com/pricing/),
[news about the expiry change](https://blog.pythonanywhere.com/129/).

## Free (Beginner) account limits

| Limit | Value |
|---|---|
| Web apps | 1, with 1 web worker, at `yourname.pythonanywhere.com` (no custom domain) |
| Web app expiry | 1 month (accounts created from 2026-01-15; older ones had 3 months). Log in and press the extend button on the Web tab to keep it alive |
| CPU | 100 CPU seconds per day for consoles and tasks (the web app itself is not counted) |
| Disk | 512 MiB |
| Consoles | 2 (browser only, no SSH) |
| Outbound internet | Only a list of allowed sites, HTTP(S). Real SMTP email to your own mail server is likely blocked: use the console email backend |
| Scheduled and always-on tasks | None for accounts created from 2026-01-15 |
| MySQL | Not for accounts created from 2026-01-15. The project uses SQLite, which is a file, so this is fine |
| HTTPS | Included |

The pricing page and the help page disagree about MySQL in places. Not found on the pages read: which Python versions are offered (look at the Web tab when you create the app) and the inactivity-deletion rule.

## Steps (from PythonAnywhere's "deploy an existing Django project" guide)

1. Create a free account (use your own real email and a strong password of your own).
2. Open a **Bash console** and run `git clone <your repository URL>` or upload the zip on the Files tab and unzip it in a Bash console.
3. Create a virtualenv with a Python version that PythonAnywhere offers (3.12 or newer matches this project; Django 6.1 needs 3.12+):
   `mkvirtualenv --python=/usr/bin/python3.12 jobenv` then `cd` into the project folder and `pip install -r requirements.txt` (slow, be patient).
4. Create `.env` in the project folder (same folder as `manage.py`):
   ```
   DEBUG=False
   SECRET_KEY=<a long random value you generate>
   ALLOWED_HOSTS=yourname.pythonanywhere.com
   ```
   Generate the key with `python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"`. Never commit this file.
5. In the console: `python manage.py migrate`, `python manage.py collectstatic`, and `python manage.py createsuperuser` (choose your own password).
6. **Web** tab: Add a new web app, choose **Manual configuration** (not "Django"), pick the same Python version, set the Virtualenv to `jobenv`.
7. Open the WSGI configuration file linked on the Web tab. Keep only the Django section, uncomment it, set the project path, and set
   `DJANGO_SETTINGS_MODULE` to `jobs.settings`. Save.
8. Static files (Web tab, Static files section): URL `/static/` to the full path of the project's `staticfiles` folder. For uploads, map `/media/` to the media folder.
9. Press **Reload**, open `https://yourname.pythonanywhere.com/en/`. If it fails, read the error log link on the Web tab.

## Do not

- Do not run `setup_demo` or reuse the `admin` / `password` demo logins on a hosted site. Those passwords are public. Create your own admin with `createsuperuser`.
- Do not put real personal data in a site you submit for marking.
- Remember to extend the web app every month while it is needed.
