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

First increment is source-level only; no runtime test evidence yet.
