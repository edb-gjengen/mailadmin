"""mailadminsite.settings_prod, the image's settings, loaded in a fresh process as the
container does."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ENV = {
    "DJANGO_SETTINGS_MODULE": "mailadminsite.settings_prod",
    "SECRET_KEY": "test-" + "abcdefghijklmnopqrstuvwxyz0123456789" * 2,
    "DPD_API_PASSWORD": "secret",
    "ALLOWED_HOSTS": "lister.neuf.no",
}


def run(*args, env=None):
    return subprocess.run(  # noqa: S603
        [sys.executable, *args],
        cwd=ROOT,
        env={"PATH": os.environ["PATH"], **ENV, **(env or {})},
        capture_output=True,
        text=True,
        check=False,
    )


def setting(names, tmp_path, env=None):
    code = (
        "import json, django; django.setup(); from django.conf import settings as s; "
        f"print(json.dumps({{n: str(getattr(s, n)) for n in {names!r}}}))"
    )
    res = run("-c", code, env={"DATA_DIR": str(tmp_path), **(env or {})})
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout)


def test_reads_the_environment(tmp_path):
    s = setting(
        ["DEBUG", "ALLOWED_HOSTS", "CSRF_TRUSTED_ORIGINS", "DPD_API_URL", "NEUF_EMAIL_DOMAIN_NAME"],
        tmp_path,
    )
    assert s == {
        "DEBUG": "False",
        "ALLOWED_HOSTS": "['lister.neuf.no']",
        "CSRF_TRUSTED_ORIGINS": "['https://lister.neuf.no']",
        "DPD_API_URL": "https://mxapi.neuf.no/api",
        "NEUF_EMAIL_DOMAIN_NAME": "studentersamfundet.no",
    }


def test_ldap_is_pacman_over_tls_without_a_bind_dn(tmp_path):
    s = setting(["AUTH_LDAP_U_SERVER_URI", "AUTH_LDAP_E_SERVER_URI", "AUTH_LDAP_U_BIND_DN"], tmp_path)
    assert s == {
        "AUTH_LDAP_U_SERVER_URI": "ldaps://pacman.neuf.no/",
        "AUTH_LDAP_E_SERVER_URI": "ldaps://pacman.neuf.no/",
        "AUTH_LDAP_U_BIND_DN": "",
    }


def test_database_is_sqlite_in_the_data_dir(tmp_path):
    s = setting(["DATABASES"], tmp_path)
    assert f"{tmp_path}/db.sqlite3" in s["DATABASES"]
    assert "sqlite3" in s["DATABASES"]


@pytest.mark.parametrize("missing", ["SECRET_KEY", "DPD_API_PASSWORD"])
def test_refuses_to_start_without_a_secret(tmp_path, missing):
    env = {k: v for k, v in ENV.items() if k != missing}
    res = subprocess.run(
        [sys.executable, "manage.py", "check"],
        cwd=ROOT,
        env={"PATH": os.environ["PATH"], "DATA_DIR": str(tmp_path), **env},
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode != 0
    assert missing in res.stderr


def test_passes_the_deploy_checks(tmp_path):
    res = run("manage.py", "check", "--deploy", "--fail-level", "WARNING", env={"DATA_DIR": str(tmp_path)})
    # HSTS is nginx's to send, for every vhost on the host
    out = res.stdout + res.stderr
    assert "ERROR" not in out
    warnings = [line for line in out.splitlines() if line.startswith("?: (security.")]
    assert all("W004" in w for w in warnings), warnings
