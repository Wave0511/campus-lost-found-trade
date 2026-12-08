"""本地后端入口：首次生成配置、迁移数据库，再启动单进程 API。"""

import argparse
import os
from pathlib import Path
import secrets
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    sys.path.insert(0, str(root))
    os.environ.setdefault("NLTK_DATA", str(root / ".local" / "nltk_data"))
    environment = root / ".env"
    if not environment.exists():
        template = (root / ".env.backend.example").read_text(encoding="utf-8")
        template = template.replace("JWT_SECRET=\n", f"JWT_SECRET={secrets.token_urlsafe(48)}\n")
        environment.write_text(template, encoding="utf-8")
        print("Created local .env with a random JWT secret.")

    from alembic import command
    from alembic.config import Config

    command.upgrade(Config(str(root / "migrations" / "alembic.ini")), "head")
    if args.prepare_only:
        return
    import uvicorn

    uvicorn.run("app.main:app", host=args.host, port=args.port, workers=1)


if __name__ == "__main__":
    main()
