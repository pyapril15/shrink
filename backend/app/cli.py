"""
Admin CLI — the only way to grant or revoke admin rights.

Keeping role changes off the HTTP API means a web vulnerability can't escalate privileges.

Usage:
    uv run python -m app.cli promote <username>
    uv run python -m app.cli demote  <username>
"""
import argparse
import sys

from app.db.session import SessionLocal
from app.services import audit, users


def change_role(username: str, role: str) -> bool:
    with SessionLocal() as db:
        user = users.get_user_by_username(db, username)
        if user is None:
            return False
        users.set_role(db, user, role)
        action = "admin.promote" if role == "admin" else "admin.demote"
        audit.add(db, action, target=user.username, detail="via CLI")
        db.commit()
        return True


def main() -> int:
    parser = argparse.ArgumentParser(prog="app.cli")
    parser.add_argument("command", choices=["promote", "demote"])
    parser.add_argument("username")
    args = parser.parse_args()
    role = "admin" if args.command == "promote" else "user"
    if not change_role(args.username, role):
        print(f"No such user: {args.username}", file=sys.stderr)
        return 1
    print(f"{args.username} is now '{role}'")
    return 0


if __name__ == "__main__":
    sys.exit(main())
