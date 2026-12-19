"""Project-only PostgreSQL cluster. No changes to the system service."""
import os
import secrets
import subprocess
import sys
from pathlib import Path

from sqlalchemy import URL

BASE = Path(__file__).resolve().parents[1] / ".localpg"
BIN = Path(os.getenv("PG_BIN", r"C:\Program Files\PostgreSQL\18\bin"))
DATA = BASE / "cluster"
KEY = BASE / "password"
PORT = 55483


def url():
    return URL.create("postgresql+psycopg", username="churn_local",
                      password=KEY.read_text().strip(), host="127.0.0.1",
                      port=PORT, database="postgres")


def manage(action):
    if action == "start":
        BASE.mkdir(exist_ok=True)
        if not DATA.exists():
            with KEY.open("x") as f:
                f.write(secrets.token_urlsafe(32))
            subprocess.run([BIN / "initdb.exe", "-D", DATA, "-U", "churn_local",
                            "--auth=scram-sha-256", "--encoding=UTF8", "--locale=C",
                            f"--pwfile={KEY}"], check=True)
        args = ["-l", BASE / "server.log", "-o", f"-h 127.0.0.1 -p {PORT}"]
    elif action == "stop":
        args = ["-m", "fast"]
    else:
        raise SystemExit("Use start or stop")
    subprocess.run([BIN / "pg_ctl.exe", "-D", DATA, "-w", action, *args], check=True)


if __name__ == "__main__":
    manage(sys.argv[1])

