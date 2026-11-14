FROM node:24-trixie-slim AS frontend
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
# Vite writes into the Django app's static files (vite.config.js)
RUN mkdir -p /src/mailadmin/static/mailadmin && npm run build

FROM python:3.14-slim-trixie AS build
COPY --from=ghcr.io/astral-sh/uv:0.13.6 /uv /bin/uv
# python-ldap and mysqlclient ship no wheels. mysqlclient stays until no database is
# copied from MySQL (pyproject.toml).
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential pkg-config libldap2-dev libsasl2-dev \
       default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*
# The venv lives outside /app so the final stage copies it as a layer of its own, which
# only a dependency change replaces.
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never UV_PROJECT_ENVIRONMENT=/venv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --group prod --no-install-project
COPY . .
COPY --from=frontend /src/mailadmin/static/mailadmin/dist mailadmin/static/mailadmin/dist
RUN DJANGO_SETTINGS_MODULE=mailadminsite.settings_prod SECRET_KEY=collectstatic DPD_API_PASSWORD=collectstatic \
    DATA_DIR=/tmp /venv/bin/python manage.py collectstatic --noinput

FROM python:3.14-slim-trixie
RUN apt-get update \
    && apt-get install -y --no-install-recommends libldap2 libsasl2-2 libmariadb3 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 937 --home-dir /app --no-create-home mailadmin \
    && mkdir /data && chown mailadmin:mailadmin /data
COPY --from=build /venv /venv
COPY --from=build /app /app
WORKDIR /app
ARG SENTRY_RELEASE=N/A
ENV PATH=/venv/bin:$PATH \
    DJANGO_SETTINGS_MODULE=mailadminsite.settings_prod \
    PYTHONUNBUFFERED=1 \
    SENTRY_RELEASE=$SENTRY_RELEASE
USER mailadmin
VOLUME /data
EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--no-control-socket", "--access-logfile", "-", "mailadminsite.wsgi"]
