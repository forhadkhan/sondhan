# Run Sondhan on Windows 10 (no admin rights needed)

**Honest note:** this was written and tested on Linux. It could not be run on Windows here. What was checked: all 34 packages
(direct and indirect) have ready-made Windows 64-bit builds for Python 3.11 and 3.12, the code has no Linux-only calls, and the `.bat` scripts force UTF-8 so
Bangla text prints in the Command Prompt. Every package in
`requirements.txt` was checked to have a ready-made Windows (64-bit) build for Python 3.11 and 3.12, so nothing needs a compiler,
but the steps below are untested on a real Windows PC. If a step differs, the troubleshooting section lists the likely causes.

Needs about 300 MB of disk and works on 4 GB RAM. No Docker, Redis or Elasticsearch.

## 1. Install Python (once)

1. Download Python 3.11 or 3.12 (64-bit) from https://www.python.org/downloads/windows/.
2. In the installer tick **Add python.exe to PATH**, then choose **Install Now** (this installs for your user, no admin needed).
3. Open **Command Prompt** (press the Windows key, type `cmd`) and check: `python --version`.

## 2. Get the project

Unzip `sondhan.zip` to a folder with a short path without spaces, for example `C:\Users\you\sondhan`.
In Command Prompt: `cd C:\Users\you\sondhan`

## 3. Install and start

**Easy way (recommended):** double-click `setup.bat` once (it needs internet, takes a few minutes), then double-click `run.bat` every time you
want to start the website. It opens your browser at http://127.0.0.1:8000/en/. Close the black window to stop it.

**By hand**, in Command Prompt:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.sample .env
python manage.py migrate
python manage.py setup_demo
python manage.py runserver
```

Open http://127.0.0.1:8000/en/ in your browser. Stop the server with Ctrl+C.
Next time only run `venv\Scripts\activate` then `python manage.py runserver`.

## 4. Log in

The login field is the **email**. Password is `password` for every demo account (local use only).

- `employer@example.com`: post jobs, see applicants with skill match, open Analytics (menu or dashboard button).
- `rahim@`, `sultana@`, `karim@`, `nusrat@`, `tanvir@`, `mitu@`, `arif@`, `farzana@` (all `example.com`): job seekers (for the Junior Django Developer job rahim scores 100%, nusrat 75%, sultana 50%, tanvir 25%, karim 0%).
- `admin@example.com`: also can open http://127.0.0.1:8000/admin/.

Emails (status changes) are printed in the Command Prompt window, not sent.
Bangla: http://127.0.0.1:8000/bn/ or the Language menu.

## 5. Run the tests

`python manage.py test` (takes a few seconds).

## Troubleshooting

1. **`'python' is not recognized`**: Python was installed without "Add to PATH". Run the installer again, choose Modify, tick the PATH option, or try `py` instead of `python` (`py -m venv venv`).
2. **`running scripts is disabled` or activate does nothing in PowerShell**: use Command Prompt (`cmd`), not PowerShell, or run `venv\Scripts\python manage.py runserver` and `venv\Scripts\pip install -r requirements.txt` without activating.
3. **`pip install` fails (timeout, "No matching distribution", or "building wheel")**: check the internet or proxy, then update pip with `python -m pip install --upgrade pip` and retry. "No matching distribution" usually means a 32-bit Python or a very new Python (3.13 and above were not checked): install 64-bit Python 3.11 or 3.12.

Other common messages: `ImproperlyConfigured: SECRET_KEY` means the `.env` file is missing (run the `copy` step);
`port already in use` means run `python manage.py runserver 8001` and open port 8001.
