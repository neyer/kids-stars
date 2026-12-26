# Star Tracker

A small Django app for tracking kids' star balances. Pick a kid from the home
screen to see their ledger, then add or remove stars with a quick-action
button or the manual form.

## Setup (already done, for reference)

```bash
source /home/mark/venvs/personal/bin/activate
pip install django
python3 manage.py migrate
```

`migrate` also seeds three default kids (Allie, Paul, Charlotte) and a few
quick actions (dinner on time, bedtime routine, screen time violation, etc.)
via a data migration, so you shouldn't need to create them by hand.

## Running the app

```bash
cd /home/mark/src/kids-stars
source /home/mark/venvs/personal/bin/activate
python3 manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser.

## Families

Every kid and adult belongs to one family, along with its quick actions and API
tokens. You have to log in to see anything, and you only ever see your own
family. An account that isn't in a family sees nothing.

- **Family admins** can add kids to their own family, optionally with a login,
  on the **Family** page.
- **Other adults** can add and remove stars and approve requests.
- **Kids** see their family's pages and can ask for stars.

New families are set up by a superuser in the admin site: create the adults'
accounts under **Users**, then add a **Family** listing them, ticking "family
admin" as needed. Quick actions are per family and are edited there too.

When upgrading from a version without families, `migrate` puts everything into
one family called "Our family" (rename it in the admin site) and makes every
existing adult a family admin.

## Deploying

The live site is https://stars.neyer.me. Commit to `master`, then:

```bash
./deploy.sh
```

This needs SSH access to `neyer.me`. The script:

1. checks you're on a clean `master` and runs the tests
2. pushes `master` to GitHub
3. on the server, stops the app and backs up the database to
   `~/kids-stars-backups/`
4. merges `origin/master`, then runs `migrate` and `collectstatic`
5. starts the app and checks that it answers

If anything fails in steps 3 to 5 on the server, it puts the old code and
database back and restarts the app. Backups aren't cleaned up automatically.

On the server the app lives in `~/kids-stars`, runs as the systemd service
`kids-stars`, and uses the Python in `~/venvs/personal`.

**Never push from the server or reset it to `origin/master`.** It has its own
commits with the live settings, including the secret key, that must stay off
GitHub. It's normal for it to be "ahead of origin".

The script doesn't install new Python packages or update the nginx and systemd
config; do those by hand first. To see what the app is doing:

```bash
ssh neyer.me sudo systemctl status kids-stars
ssh neyer.me sudo journalctl -u kids-stars -n 50
```

To undo a deploy later, prefer `git revert` and deploying again. Restoring a
backup loses any stars added since it was made.

## Admin site

The admin site covers every family, so only superusers can get in. It has its
own login page and isn't linked from the app. Create a superuser once:

```bash
python3 manage.py createsuperuser
```

Then log in at http://127.0.0.1:8000/admin/. Being a superuser doesn't put you in
a family: to use the app with that account, add it to one.

## Data

Everything is stored in `db.sqlite3` in the project root (SQLite).

## Parents and kids

Adults in a family are **parents**: they can add and remove stars, use the Quick
tap page, and approve requests.

Family admins can set up a login when they add a kid. To give an existing kid
one:

```bash
python3 manage.py create_kid_login Allie allie   # prompts for a password
```

Run it again to reset the password. If two families have a kid with that name,
say which with `--family "Our family"`. Kids land on their own page, where they can
ask for stars for a listed activity (any positive quick action) or a custom
one. Requests show up on the **Requests** page (with a count in the header) and
on the kid's page; stars are only added once a parent approves.

## REST API

Other apps can read balances and add or remove stars. Each app needs a token:

```bash
python3 manage.py create_api_token "Home Assistant"
```

A token belongs to one family and can't reach any other; if there's more than
one, pass `--family`. The key is printed once and only a hash is stored. Tokens can also be created,
and revoked (untick "active"), in the admin under **Api tokens**.

Send the key on every request as `Authorization: Bearer <key>`. A kid can be
referred to by id or by name (case-insensitive).

| Method   | Path                          | What it does |
|----------|-------------------------------|--------------|
| `GET`    | `/api/kids/`                  | All kids in the token's family, with `balance` and `pending_stars` (requested, not yet approved) |
| `GET`    | `/api/kids/<kid>/`            | One kid, with recent transactions (`?limit=50`, max 500) |
| `POST`   | `/api/kids/<kid>/stars/`      | Add stars: `{"delta": 3, "reason": "Read a book"}`; a negative delta removes them |
| `DELETE` | `/api/transactions/<id>/`     | Undo a transaction |

```bash
curl -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
     -d '{"delta": 1, "reason": "Practiced piano"}' \
     http://127.0.0.1:8000/api/kids/allie/stars/
```

Errors come back as `{"error": "..."}` with status 400, 401, 404 or 405.
