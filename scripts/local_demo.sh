#!/usr/bin/env bash
# Run from a checkout with requirements.txt installed. Local only, fictional only.
set -euo pipefail
cd "$(dirname "$0")/.."
demo_dir="$(mktemp -d "${TMPDIR:-/tmp}/educa-fictional.XXXXXX")"
export EDUCA_DEMO=1 EDUCA_DEBUG=1
export EDUCA_DB_PATH="$demo_dir/educa-demo.sqlite3"
export EDUCA_MEDIA_ROOT="$demo_dir/media"
export EDUCA_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
printf 'Fictional demo data directory: %s\n' "$demo_dir"
python manage.py check
python manage.py migrate --noinput
python manage.py seed_demo --fictional
printf '\nChoose temporary local passwords for both fictional accounts.\n'
python manage.py changepassword demo-instructor
python manage.py changepassword demo-learner
printf '\nOpen http://127.0.0.1:8000/ and sign in. Ctrl-C stops the demo.\n'
python manage.py runserver 127.0.0.1:8000 --noreload
