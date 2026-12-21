"""Read-only inspection of locally authorised data sources. No user-supplied SQL."""

from contextlib import contextmanager, closing
from pathlib import Path
import sqlite3
import ssl
import os
import re

PORTS = {
    "PostgreSQL": 5432,
    "MySQL": 3306,
    "MariaDB": 3306,
    "SQL Server": 1433,
    "Oracle": 1521,
    "MongoDB": 27017,
}
LOCAL = ("SQLite", "DuckDB")
ENGINES = [*LOCAL, *PORTS]


class SafeError(Exception):
    """An operator-safe message with no driver text."""


def validate(c):
    engine = c.get("engine")
    if engine not in ENGINES:
        raise SafeError("Select a supported database engine.")
    if engine in LOCAL:
        p = Path(c.get("file", "")).expanduser()
        if not p.is_file():
            raise SafeError("Choose an existing, trusted local database file.")
        return
    host = c.get("host", "").lower().strip()
    if not re.fullmatch(r"[a-z0-9.-]+", host) or host not in {
        h.strip().lower() for h in os.getenv("SCOPE_HOSTS", "").split(",")
    }:
        raise SafeError(
            "Host unavailable. Add this exact hostname to SCOPE_HOSTS before starting Scope."
        )
    if not 0 < int(c.get("port") or PORTS[engine]) < 65536:
        raise SafeError("Enter a valid port.")
    if not re.fullmatch(r"[\w.-]+", c.get("database", "")) or not c.get("user"):
        raise SafeError("Enter a database name and a dedicated reader account.")
    if c.get("secret") and not re.fullmatch(r"SCOPE_PASS_[A-Z0-9_]+", c["secret"]):
        raise SafeError(
            "Use a password variable named SCOPE_PASS_ followed by a connection name."
        )


def quote(name, engine):
    if engine in ("MySQL", "MariaDB"):
        return "`" + name.replace("`", "``") + "`"
    if engine == "SQL Server":
        return "[" + name.replace("]", "]]") + "]"
    return '"' + name.replace('"', '""') + '"'


class Relational:
    def __init__(self, db, engine):
        self.db, self.engine = db, engine

    def catalog(self):
        e = self.engine
        queries = {
            "SQLite": "SELECT '',name FROM pragma_table_list WHERE schema='main' AND type='table' AND name NOT LIKE 'sqlite\\_%' ESCAPE '\\' ORDER BY name",
            "DuckDB": "SELECT table_schema, table_name FROM information_schema.tables WHERE table_type='BASE TABLE' ORDER BY 1,2",
            "PostgreSQL": """SELECT n.nspname, c.relname FROM pg_catalog.pg_class c
            JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
            WHERE c.relkind='r' AND n.nspname NOT LIKE 'pg\\_%' AND n.nspname <> 'information_schema'
            AND has_schema_privilege(n.oid,'USAGE') ORDER BY 1,2""",
            "MySQL": "SELECT '',TABLE_NAME FROM information_schema.tables WHERE TABLE_SCHEMA=DATABASE() AND TABLE_TYPE='BASE TABLE' ORDER BY 2",
            "SQL Server": "SELECT TABLE_SCHEMA,TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE='BASE TABLE' ORDER BY 1,2",
            "Oracle": "SELECT owner,table_name FROM all_tables WHERE owner NOT IN ('SYS','SYSTEM','XDB','CTXSYS','MDSYS','DBSNMP','ORDSYS') ORDER BY 1,2",
        }
        with closing(self.db.cursor()) as cur:
            cur.execute(queries["MySQL" if e == "MariaDB" else e])
            return [(a or "", b) for a, b in cur.fetchall()]

    @contextmanager
    def read(self, ref, limit=None):
        e = self.engine
        name = ".".join(quote(x, e) for x in ref if x)
        prefix = "SELECT "
        if e == "PostgreSQL":
            name = "ONLY " + name
        suffix = ""
        if limit is not None:
            if e == "SQL Server":
                prefix += f"TOP ({int(limit)}) "
            elif e == "Oracle":
                suffix = f" FETCH FIRST {int(limit)} ROWS ONLY"
            else:
                suffix = f" LIMIT {int(limit)}"
        sql = prefix + "* FROM " + name + suffix
        if e == "PostgreSQL":
            # Each portal lives in a read-only transaction. A failed table cannot poison the next one.
            self.db.rollback()
            cur = self.db.cursor(name="scope_inspection")
        elif e in ("MySQL", "MariaDB"):
            from pymysql.cursors import SSCursor

            cur = self.db.cursor(SSCursor)
        else:
            cur = self.db.cursor()
        with closing(cur):
            cur.execute(sql)
            columns = [x[0] for x in cur.description]

            def rows():
                while batch := cur.fetchmany(128):
                    for line in batch:
                        yield dict(zip(columns, line))

            yield columns, rows()


class Documents:
    def __init__(self, db):
        self.db = db

    def catalog(self):
        return [
            ("", x)
            for x in sorted(
                self.db.list_collection_names(filter={"type": "collection"})
            )
            if not x.startswith("system.")
        ]

    @contextmanager
    def read(self, ref, limit=None):
        with self.db[ref[1]].find(
            {}, batch_size=128, max_time_ms=120000, limit=limit or 0
        ) as cursor:
            yield [], iter(cursor)


@contextmanager
def connect(c):
    validate(c)
    engine = c["engine"]
    if engine in LOCAL:
        p = Path(c["file"]).expanduser().resolve(strict=True)
        if engine == "SQLite":
            with closing(
                sqlite3.connect(p.as_uri() + "?mode=ro", uri=True, timeout=4)
            ) as db:
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("PRAGMA query_only=ON")
                db.execute("PRAGMA temp_store=MEMORY")
                db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 16 * 1024 * 1024)
                yield Relational(db, engine)
        else:
            import duckdb

            with closing(
                duckdb.connect(
                    str(p),
                    read_only=True,
                    config={
                        "enable_external_access": "false",
                        "allow_unsigned_extensions": "false",
                        "autoinstall_known_extensions": "false",
                        "autoload_known_extensions": "false",
                    },
                )
            ) as db:
                yield Relational(db, engine)
        return
    host = c["host"].lower().strip()
    port = int(c.get("port") or PORTS[engine])
    name = c["database"]
    user = c["user"]
    pwd = os.getenv(c.get("secret") or "SCOPE_PASS_DB")
    if not pwd:
        raise SafeError(
            "Password variable is missing. Set it on the scanner host and restart."
        )
    ca = os.getenv("SCOPE_CA")
    if engine == "PostgreSQL":
        import psycopg

        db = psycopg.connect(
            host=host,
            port=port,
            dbname=name,
            user=user,
            password=pwd,
            sslmode="verify-full",
            sslrootcert=ca or "system",
            connect_timeout=8,
            options="-c default_transaction_read_only=on -c statement_timeout=120000 -c lock_timeout=3000 -c search_path=pg_catalog",
        )
    elif engine in ("MySQL", "MariaDB"):
        import pymysql

        db = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=pwd,
            database=name,
            connect_timeout=8,
            read_timeout=120,
            write_timeout=8,
            local_infile=False,
            ssl=ssl.create_default_context(cafile=ca),
        )
        with closing(db.cursor()) as cur:
            cur.execute("SHOW SESSION STATUS LIKE 'Ssl_cipher'")
            if not cur.fetchone()[1]:
                db.close()
                raise SafeError("A verified TLS connection is required.")
            cur.execute("START TRANSACTION READ ONLY")
    elif engine == "SQL Server":
        import pyodbc

        def esc(v):
            return "{" + v.replace("}", "}}") + "}"

        db = pyodbc.connect(
            "DRIVER={ODBC Driver 18 for SQL Server};Encrypt=yes;TrustServerCertificate=no;ApplicationIntent=ReadOnly;"
            + f"SERVER=tcp:{host},{port};DATABASE={esc(name)};UID={esc(user)};PWD={esc(pwd)};",
            timeout=8,
        )
        db.timeout = 120
    elif engine == "Oracle":
        import oracledb

        db = oracledb.connect(
            user=user,
            password=pwd,
            host=host,
            port=port,
            service_name=name,
            protocol="tcps",
            ssl_server_dn_match=True,
            ssl_context=ssl.create_default_context(cafile=ca),
            tcp_connect_timeout=8,
        )
        db.call_timeout = 120000
        with closing(db.cursor()) as cur:
            cur.execute("SET TRANSACTION READ ONLY")
    elif engine == "MongoDB":
        from pymongo import MongoClient

        with MongoClient(
            host=host,
            port=port,
            username=user,
            password=pwd,
            authSource=name,
            tls=True,
            tlsCAFile=ca,
            serverSelectionTimeoutMS=8000,
            socketTimeoutMS=120000,
            directConnection=True,
        ) as mongo:
            yield Documents(mongo[name])
        return
    with closing(db):
        yield Relational(db, engine)
