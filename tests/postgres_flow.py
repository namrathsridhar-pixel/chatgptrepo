from pathlib import Path
import subprocess, tempfile, secrets
import psycopg
from scanner.sources import Relational
from scanner.engine import scan
from scanner.policy import EMPTY
import pgserver

bin = Path(pgserver.__file__).parent / "pginstall" / "bin"
with tempfile.TemporaryDirectory() as tmp:
    pwd = secrets.token_urlsafe(32)
    p = Path(tmp)
    (p / "pwd").write_text(pwd)
    subprocess.run(
        [
            bin / "initdb",
            "--auth=scram-sha-256",
            "--pwfile=" + str(p / "pwd"),
            "-D",
            p / "data",
            "-U",
            "pgadmin",
            "--locale=C",
            "-E",
            "UTF8",
        ],
        check=True,
    )
    pg = [bin / "pg_ctl", "-D", p / "data", "-w"]
    subprocess.run(
        pg
        + [
            "-o",
            "-h 127.0.0.1 -p 51369 -c unix_socket_directories='' -c jit=off",
            "-l",
            p / "pg.log",
            "start",
        ],
        check=True,
    )
    try:
        with psycopg.connect(
            host="127.0.0.1",
            port=51369,
            user="pgadmin",
            password=pwd,
            dbname="postgres",
            autocommit=True,
        ) as db:
            db.execute("CREATE TABLE people(email TEXT)")
            db.execute("INSERT INTO people VALUES ('synthetic@example.invalid')")
            db.execute("CREATE TABLE second(a TEXT)")
            db.execute("INSERT INTO second VALUES ('masked@example.invalid')")
            db.execute("CREATE TABLE restricted(id BIGINT)")
            db.execute("CREATE ROLE scanner LOGIN PASSWORD '" + pwd + "'")
            db.execute("GRANT SELECT ON people, second TO scanner")
        with psycopg.connect(
            host="127.0.0.1",
            port=51369,
            user="scanner",
            password=pwd,
            dbname="postgres",
            options="-c default_transaction_read_only=on -c search_path=pg_catalog",
        ) as db:
            r = scan(Relational(db, "PostgreSQL"), "test", "PostgreSQL", EMPTY)
            print(r["inventory"], r["rows"], r["gaps"])
            assert len(r["findings"]) == 2 and r["coverage"] == "Partial"
    finally:
        subprocess.run(pg + ["stop"])
