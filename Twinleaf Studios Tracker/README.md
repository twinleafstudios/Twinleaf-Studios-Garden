# Twinleaf Studios Tracker

A clean Python tracker for YouTube production pipelines (animatic short films, comic dubs, and other videos), with contributor check-ins and panel-level organization.

## Features

- Project templates with default task categories by content type
- Visual dashboard for project-level progress
- Per-project task editor (status, progress, priority, assignee, due date, notes)
- Contributor check-in mode so team/outside users can submit:
  - personal work reports
  - notes
  - blockers
  - hours worked
- Panel management:
  - set number of panels per project
  - edit panel status/title/assignment
  - detailed notes for each panel (shot, dialogue/audio, art direction)
- Task and panel activity logs
- Optional branding via logo upload (`logo.png`)
- Local JSON persistence (`tracker_data.json`)

## Super Easy Start (No VS Code)

### Local (just you)

1. In Finder, open this folder:
   `/Users/connorcarew/Documents/Twinleaf Studios Tracker`
2. Double-click:
   `run_local.command`
3. Open:
   `http://localhost:8501`

### Shared (multiple users on same Wi-Fi/LAN)

1. On the host Mac, double-click:
   `run_shared.command`
2. It will print a URL like:
   `http://192.168.1.25:8501`
3. Teammates open that URL in any browser on the same network.

## Internet Access (No Local Terminal Running)

Use Render so the app runs in the cloud 24/7 and everyone can open one URL.

### One-time setup (browser only)

1. Put this project in a GitHub repo (you can do this from GitHub web upload if you want no terminal).
2. Go to [Render](https://render.com/) and create an account.
3. Click `New +` -> `Blueprint`.
4. Connect your GitHub repo and select this folder/repo.
5. Render will detect `render.yaml` and create the service.
6. In Render service settings, add:
   - `APP_PASSWORD` = your team access password (recommended)
7. Deploy. Render gives you a public URL like:
   - `https://your-app-name.onrender.com`

### Result

- Anyone with the URL (and password if enabled) can use it from anywhere.
- You do not need to keep your Mac or terminal running.
- Data persists on Render disk via `DATA_DIR=/var/data` from `render.yaml`.

## Manual Start (Terminal)

1. Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
streamlit run app.py
```

4. Open the local URL Streamlit prints (usually `http://localhost:8501`).

## Usage

- `Dashboard` mode: high-level status across all projects.
- `Project Manager` mode: direct project/task/panel management.
- `Contributor Check-in` mode: simplified interface for reports from collaborators.

## Notes

- Data is saved in `tracker_data.json`.
- Logo upload in the sidebar saves to `logo.png` and appears in the app header.
- This is single-file local storage by default; for larger teams, use a hosted Streamlit deployment plus shared storage/database.
- If teammates cannot connect in shared mode, allow incoming connections for Terminal/Python in macOS Firewall settings.
- For public hosting, set `APP_PASSWORD` in host environment variables to restrict access.
