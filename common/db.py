import os

import psycopg


def _sslmode(host: str) -> str | None:
    explicit = os.environ.get("POSTGRES_SSL", "").strip()
    if explicit:
        return explicit
    if host.endswith(".supabase.co") or host.endswith(".pooler.supabase.com"):
        return "require"
    return None


def connect(host_override: str | None = None, dsn: str | None = None):
    database_url = (dsn or os.environ.get("DATABASE_URL", "")).strip()
    if database_url and not host_override:
        kwargs = {}
        sslmode = os.environ.get("POSTGRES_SSL", "").strip()
        if sslmode and "sslmode=" not in database_url:
            kwargs["sslmode"] = sslmode
        # El Transaction Pooler (puerto 6543) no conserva prepared statements entre transacciones
        if ":6543" in database_url:
            kwargs["prepare_threshold"] = None
        return psycopg.connect(database_url, **kwargs)

    host = host_override or os.environ.get("POSTGRES_HOST", "postgres")
    port = int(os.environ.get("POSTGRES_PORT", "5432"))
    kwargs = {
        "host": host,
        "port": port,
        "dbname": os.environ.get("POSTGRES_DB", "observatorio"),
        "user": os.environ.get("POSTGRES_USER", "observatorio"),
        "password": os.environ.get("POSTGRES_PASSWORD", "cambialo_en_local"),
    }
    sslmode = _sslmode(host)
    if sslmode:
        kwargs["sslmode"] = sslmode
    if port == 6543:
        kwargs["prepare_threshold"] = None
    return psycopg.connect(**kwargs)
