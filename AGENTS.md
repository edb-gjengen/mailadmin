# AGENTS.md

Django app behind lister.neuf.no: who may manage which email lists. The lists themselves are aliases in
mxapi (git.neuf.no/edb/django-postfix-dovecot-api), which mailadmin calls over HTTP (`mailadmin/api.py`).
See README.md for setup.

## Rules

- Use [Conventional Commits](https://www.conventionalcommits.org/): `feat: …`, `fix(api): …`,
  `chore(deps): …`.
- Django stays on 5.2 LTS until the next LTS.
- Keep pytest's coverage of `mailadmin/` and `mailadminsite/` at 100%; it fails below 95%.
- The frontend calls `/api/orgunits/`, `/api/domains/`, `/api/aliases/` (GET and POST) and
  `/api/aliases/delete/` (POST). Keep their URLs and fields, or change both sides together.
- mxapi's `tests/test_mailadmin_contract.py` replays the calls `mailadmin/api.py` makes. Change them
  together.
- `SourcePrefixOwner` and `PrefixQueryset.as_regex` decide what a user may change. A prefix is literal text,
  matched case-insensitively, and an empty pattern grants nothing.
- Production settings come from the environment (`mailadminsite/settings_prod.py`). No secrets in the repo.
- `mysqlclient` is in the `prod` group only to copy the database from dreamcast's MariaDB to SQLite. Drop
  it once that is done.
