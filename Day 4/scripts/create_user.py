"""CLI setup script to create or update a LexCite AI user safely (no default public credentials)."""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import get_session, init_db  # noqa: E402
from app.services.auth_service import AuthService, AuthValidationError  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Create or update a LexCite AI user account.")
    parser.add_argument("--username", required=True, help="Lowercase username (3-64 chars: a-z, 0-9, ., _, -)")
    parser.add_argument("--password", default="", help="Password (min 8 chars). If omitted, prompts securely.")
    parser.add_argument("--full-name", default="", help="Display name for header and audit attribution.")
    parser.add_argument("--role", default="associate", choices=["associate", "admin"], help="User role.")
    parser.add_argument(
        "--update-password",
        action="store_true",
        help="Update the password if the username already exists.",
    )
    args = parser.parse_args()

    password = args.password
    if not password:
        password = getpass.getpass("Password (min 8 chars): ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Error: Passwords do not match.", file=sys.stderr)
            return 1

    init_db()
    auth_service = AuthService()
    with get_session() as db:
        existing = auth_service.get_user_by_username(db, args.username)
        if existing is not None:
            if not args.update_password:
                print(
                    f"Error: User '{existing.username}' already exists. Pass --update-password to rotate password.",
                    file=sys.stderr,
                )
                return 1
            try:
                auth_service.set_password(db, existing, password)
                if args.full_name.strip():
                    existing.full_name = " ".join(args.full_name.split()).strip()[:128]
                existing.role = args.role
            except AuthValidationError as exc:
                print(f"Validation error: {exc}", file=sys.stderr)
                return 1
            print(f"Updated password and profile for user '{existing.username}' (role={existing.role}).")
            return 0

        try:
            user = auth_service.create_user(
                db=db,
                username=args.username,
                password=password,
                full_name=args.full_name,
                role=args.role,
            )
        except AuthValidationError as exc:
            print(f"Validation error: {exc}", file=sys.stderr)
            return 1
        print(f"Created user '{user.username}' (id={user.id}, role={user.role}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
