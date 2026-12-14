import logging
import re

import requests
from django.conf import settings
from requests.auth import HTTPBasicAuth
from requests.exceptions import ConnectionError  # noqa: A004
from rest_framework import exceptions, status

logger = logging.getLogger(__name__)

# Seconds to connect to mxapi and to wait for its answer
TIMEOUT = (5, 30)

# The header naming the person a change is made for, kept in mxapi's audit log. mxapi refuses a request whose name
# doesn't match ACTOR, so a name that doesn't is left out rather than blocking the change.
ACTOR_HEADER = "X-Acting-User"
ACTOR = re.compile(r"[A-Za-z0-9._@+-]{1,150}")


class DPDAPIException(exceptions.APIException):
    status_code = 503
    detail = "Unknown error."

    def __init__(self, status_code, detail):
        self.status_code = status_code
        self.detail = detail


class DjangoPostfixDovecotAPI:
    """
    django-postfix-dovecot-api

    https://git.neuf.no/edb/django-postfix-dovecot-api#tab-readme

    """

    def __init__(
        self,
        base_url=settings.DPD_API_URL,
        username=settings.DPD_API_USERNAME,
        password=settings.DPD_API_PASSWORD,
    ):
        self.base_url = base_url
        self.username = username
        self.password = password

    def _request(self, method, path, params=None, json=None, actor=None):
        headers = {"content-type": "application/json"}
        if actor and ACTOR.fullmatch(actor):
            headers[ACTOR_HEADER] = actor
        elif actor:
            logger.warning("Not naming %r to mxapi: it isn't a name mxapi accepts", actor)
        url = f"{self.base_url}{path}"

        try:
            r = requests.request(
                method,
                url,
                params=params,
                auth=HTTPBasicAuth(self.username, self.password),
                json=json,
                headers=headers,
                timeout=TIMEOUT,
            )
        except (ConnectionError, requests.exceptions.Timeout) as e:
            msg = f"mxapi at {url} unavailable {e!s}"
            logger.warning(msg)
            raise DPDAPIException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail={"error": msg})  # noqa: B904

        try:
            r.raise_for_status()
        except requests.exceptions.RequestException as e:
            logger.warning(f"mxapi errored {e.response}")
            try:
                raise DPDAPIException(status_code=e.response.status_code, detail=e.response.json())
            except ValueError:
                raise DPDAPIException(status_code=e.response.status_code, detail="mxapi fatal error")  # noqa: B904

        try:
            ret = r.json()
        except ValueError:
            return None

        return ret

    # actor is passed per call, never kept on the client: views share one instance across requests
    def create_aliases(self, aliases, actor=None):
        return self._request("POST", "/aliases/create_bulk/", json=aliases, actor=actor)

    def delete_aliases(self, aliases, actor=None):
        return self._request("DELETE", "/aliases/delete_bulk/", json=aliases, actor=actor)

    def list_aliases_regex(self, regex):
        """Limit aliases by regular expression and domain name
        :param regex: Regular expression filtering out aliases
        """
        params = {
            "domain__name": settings.NEUF_EMAIL_DOMAIN_NAME,
            "source__iregex": regex,
        }
        return self._request("GET", "/aliases/", params=params)

    def list_domains(self, name=None):
        params = {}

        if name is not None:
            params["name"] = name

        return self._request("GET", "/domains/", params=params)
