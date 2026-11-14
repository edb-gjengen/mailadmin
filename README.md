# mailadmin

[lister.neuf.no](https://lister.neuf.no): where the boards of DNS's societies and committees manage
their email lists. A list is a set of aliases in [mxapi](https://git.neuf.no/edb/django-postfix-dovecot-api),
which postfix on lynx reads. mailadmin keeps only who may manage which lists: org units, their address
prefixes and the LDAP groups that administer them, edited in Django's admin.

Users log in with their DNS account (LDAP on pacman), by username or email address. LDAP's groups are
mirrored on every login; `dns-aktiv` may log in, `edb` is staff and `edbadmin` superuser. A user may
manage the lists whose address starts with a prefix of an org unit one of their groups administers,
followed by `-` or `@`: `kak` covers `kak@` and `kak-styret@`.

## Development

Tools come from [mise](https://mise.jdx.dev): Python, uv, node and prek.

```sh
mise install
uv sync
mise run frontend-build              # or frontend-watch, beside the server
uv run manage.py migrate
uv run manage.py createsuperuser     # a local login; no LDAP needed
mise run server                      # http://localhost:8000
```

The lists page talks to mxapi at `DPD_API_URL` (`mailadminsite/settings.py`), so run mxapi beside it or
override it in an untracked `mailadminsite/local_settings.py`.

```sh
mise run test     # pytest (100% coverage of the app) and vitest
mise run lint     # prek's hooks, eslint and prettier
prek install      # the hooks on every commit
```

## Layout

- `mailadmin/`: models, the API the frontend calls (`/api/`), the LDAP backends and the pages.
- `mailadminsite/`: settings. `settings_prod.py` is the image's, from the environment.
- `frontend/`: the lists page, React on Vite. It builds into `mailadmin/static/mailadmin/dist`.
- `tests/`: pytest, with a fake LDAP directory (`fakeldap.py`) and mxapi faked by `responses`.

## Deployment

CI (`.gitea/workflows/ci.yaml`) tests every push. On master, while the repository variable `DEPLOY_LYNX`
is `true`, it builds `git.neuf.no/edb/mailadmin:<sha>` and runs `ssh mailadmin-deploy@lynx.neuf.no <sha>`,
which migrates and replaces the container. The stack on lynx is the `mailadmin` role in edb-infra.

The image reads, besides `SECRET_KEY`, `DPD_API_PASSWORD` and `ALLOWED_HOSTS`: `DATA_DIR` (the SQLite
database, `/data`), `DPD_API_URL`, `DPD_API_USERNAME`, `NEUF_EMAIL_DOMAIN_NAME`, `LDAP_URL` and
`SENTRY_DSN`, the mailadmin project in Bugsink.
