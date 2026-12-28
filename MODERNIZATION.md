# Educa modernization — isolated development only

Target: Django 5.2 LTS, Python 3.12. Original master remains intact. Do not run with the historical tracked database or media. Public repository: never commit secrets, learner data or proprietary curriculum. Confirm rights to tutorial-derived code and assets before commercialization.

## Local fictional setup

Create a virtual environment, install requirements.txt, set EDUCA_SECRET_KEY to a new local development secret, set EDUCA_DEBUG=1 for local testing, and set EDUCA_DB_PATH to a new disposable SQLite path. Run `python manage.py check`, `python manage.py migrate`, `python manage.py test`, then local-only `python manage.py runserver 127.0.0.1:8000`. No deployment authorized. Dependencies are constrained, not yet resolved or locked. Existing historical artifacts remain in Git; .gitignore does not remove them.

## Acceptance backlog
- EDU-01: supported framework, clean migration, reproducible locked dependencies, offline fixture startup.
- EDU-02: authenticated role isolation, CSRF-protected ordering and logout, no cross-owner content changes, secure configuration and upload checks.
- EDU-03: instructor creates and orders a fictional course; learner enrolls and opens only authorized lessons; empty courses work.
- EDU-04: accessible learner portal, progress and workbook requirements aligned with existing AD learning platform.
- EDU-05: assessments and certificates with privacy and role tests.
- EDU-06: independent QA, licensing review, owner acceptance before any release.

The Django 5.2 branch has passed 22 automated tests as of commit d0e22cd. See GitHub Actions for newer candidate results.

## Local demo course

Use a new, empty local database; never point the seed command at the original tracked database. Set a fresh local secret separately, then run:

```sh
export EDUCA_DEBUG=1 EDUCA_DEMO=1
export EDUCA_DB_PATH="$PWD/educa-demo.sqlite3"
export EDUCA_MEDIA_ROOT="$PWD/educa-demo-media"
python manage.py migrate
python manage.py seed_demo --fictional
python manage.py changepassword demo-instructor
python manage.py changepassword demo-learner
python manage.py runserver 127.0.0.1:8000
```

The command refuses nonempty databases and creates no default passwords. The original historical data was not modified. In the demo, an instructor can add a YouTube or Vimeo lesson and an enrolled learner can open a validated external watch link. No automatic player, private video hosting, captions, playback completion, or third-party availability checks are implemented. Do not rely on public/unlisted links for confidential paid material.

## December 28 candidate validation and demo

Install the locally validated dependency versions in a fresh Python 3.12 virtual environment:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-demo-lock.txt
bash scripts/local_demo.sh
```

The launcher creates a fresh temporary directory, generates a random local secret, migrates and seeds only fictional data, prompts for temporary passwords and starts a loopback-only server. It does not modify the tracked historical database. The directory remains available after stopping the server; discard it when finished. Sign in as `demo-instructor` and choose **Instructor courses** to create/edit courses and lessons, or sign in as `demo-learner` and use **My learning**. Add a video from the instructor module page using a supported HTTPS public watch URL you have permission to use; the learner sees an external watch link, not an embedded player.

See [the candidate QA evidence](evidence/2026-12-28/README.md) and optional local Chromium smoke script. The original 31 tests passed; the patched candidate passed 35 tests plus the browser walkthrough. Ordering now uses locally served up/down buttons instead of external drag-and-drop JavaScript. This is a local demo only, not production approval. The locked file is a version snapshot of the validation environment, not a hash-pinned supply-chain lock.
