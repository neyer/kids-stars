#!/usr/bin/env bash
# Deploys master to the live site. See "Deploying" in README.md.
#
# Runs the tests, pushes master to GitHub, then on the server: stops the app,
# backs up the database, merges, migrates and starts it again. If a step on
# the server fails, the old code and database are put back.
set -euo pipefail

HOST=${DEPLOY_HOST:-neyer.me}
URL=${DEPLOY_URL:-https://stars.neyer.me}
PYTHON=${PYTHON:-$HOME/venvs/personal/bin/python}

cd "$(dirname "$0")"
die() { echo "deploy: $*" >&2; exit 1; }

[ "$(git branch --show-current)" = master ] || die "switch to master first."
[ -z "$(git status --porcelain)" ] || die "commit or stash your changes first."

echo "== Testing"
"$PYTHON" manage.py makemigrations --check --dry-run
"$PYTHON" manage.py test --parallel 4

echo "== Pushing to GitHub"
git push origin master

echo "== Deploying to $HOST"
# Everything is in functions so bash has read the whole script before it starts.
ssh -o BatchMode=yes "$HOST" bash -s <<'REMOTE'
set -eE -o pipefail

APP=$HOME/kids-stars
BACKUPS=$HOME/kids-stars-backups
PY=$HOME/venvs/personal/bin/python
SERVICE=kids-stars

rollback() {
    trap - ERR
    set +e
    echo "FAILED: putting the old version back" >&2
    sudo systemctl stop "$SERVICE"
    git merge --abort 2>/dev/null
    git reset -q --keep "$old"
    if [ -n "$backed_up" ]; then cp -p "$backup" db.sqlite3; fi
    sudo systemctl start "$SERVICE"
    echo "Back on $(git log --oneline -1). Service is $(systemctl is-active "$SERVICE")." >&2
    exit 1
}

main() {
    cd "$APP"
    [ "$(git branch --show-current)" = master ] || { echo "Server isn't on master." >&2; exit 1; }
    [ -z "$(git status --porcelain)" ] || { echo "Server has uncommitted changes." >&2; exit 1; }
    git fetch -q origin
    if git merge-base --is-ancestor origin/master HEAD; then
        echo "Server already has the latest master; nothing to do."
        exit 0
    fi

    old=$(git rev-parse HEAD)
    backed_up=
    mkdir -p -m 700 "$BACKUPS"
    backup=$BACKUPS/db-$(date +%Y%m%d-%H%M%S).sqlite3

    trap '' HUP  # finish (or roll back) even if the connection drops
    trap rollback ERR INT TERM
    sudo systemctl stop "$SERVICE"
    cp -p db.sqlite3 "$backup"
    backed_up=1
    echo "Backed up the database to $backup"
    # A merge, not a reset: the server has its own commits (settings, secret key).
    git merge -q --no-edit origin/master
    "$PY" manage.py migrate --noinput
    "$PY" manage.py collectstatic --noinput
    sudo systemctl start "$SERVICE"
    curl -sSf -o /dev/null --retry 10 --retry-delay 1 --retry-connrefused --max-time 10 \
        -H "X-Forwarded-Proto: https" http://127.0.0.1:8000/login/
    trap - ERR INT TERM
    echo "Now running $(git log --oneline -1)"
}

main </dev/null
REMOTE

echo "== Checking $URL"
curl -sSf -o /dev/null --max-time 15 "$URL/login/" || die "the server is up but $URL isn't answering."
echo "Done: $URL is up."
