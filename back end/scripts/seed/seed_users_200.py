"""Seed 200 user accounts into the SQLite database.

- Creates users with role='user'
- Emails: user001@example.com ... user200@example.com
- Usernames: user001 ... user200
- Password (default): 123456

Run:
  python seed_users_200.py
"""

import sys
from pathlib import Path
_BACKEND_DIR = str(Path(__file__).resolve().parents[2])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from werkzeug.security import generate_password_hash

from app import app
from models import db, User


DEFAULT_PASSWORD = "123456"
COUNT = 200
EMAIL_DOMAIN = "example.com"


def main():
    created = 0
    skipped = 0

    with app.app_context():
        db.create_all()

        for i in range(1, COUNT + 1):
            username = f"user{i:03d}"
            email = f"{username}@{EMAIL_DOMAIN}".lower()

            exists = User.query.filter((User.username == username) | (User.email == email)).first()
            if exists:
                skipped += 1
                continue

            user = User(
                username=username,
                email=email,
                password=generate_password_hash(DEFAULT_PASSWORD, method="pbkdf2:sha256"),
                role="user",
                oauth_provider=None,
                is_verified=True,
            )
            db.session.add(user)
            created += 1

        db.session.commit()

    print(f"Seed complete. Created: {created}, skipped(existing): {skipped}")
    print(f"Login with any seeded user: user001@{EMAIL_DOMAIN} / {DEFAULT_PASSWORD}")


if __name__ == "__main__":
    main()
