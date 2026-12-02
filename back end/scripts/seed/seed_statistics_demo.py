"""Seed demo data for the statistics dashboard.

Usage:
  python seed_statistics_demo.py

This will:
- Ensure a few demo users exist (if there are no 'user' accounts).
- Ensure some birds have season + conservation_status filled (only if missing).
- Insert a batch of RecognitionResult rows spread across recent days.

Safe to re-run: it only adds new RecognitionResult rows.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta

import sys
from pathlib import Path
_BACKEND_DIR = str(Path(__file__).resolve().parents[2])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app import app
from models import db, User, Bird, RecognitionResult


def _ensure_demo_users(min_users: int = 30) -> list[User]:
    users = User.query.filter(User.role == "user").all()
    if len(users) >= min_users:
        return users

    # If there are zero users, create a demo batch.
    if len(users) == 0:
        for i in range(1, min_users + 1):
            u = User(
                username=f"demo_user_{i}",
                email=f"demo_user_{i}@example.com",
                password=None,
                role="user",
                oauth_provider=None,
                is_verified=True,
            )
            db.session.add(u)
        db.session.commit()
        users = User.query.filter(User.role == "user").all()

    return users


def _fill_bird_fields(max_updates: int = 120) -> None:
    """Fill missing Bird.season / Bird.conservation_status without overwriting existing values."""

    seasons = [
        "Xuân",
        "Hạ",
        "Thu",
        "Đông",
        "Quanh năm",
    ]

    # LC/NT/VU/EN/CR: common IUCN-like statuses
    statuses = ["LC", "NT", "VU", "EN", "CR"]

    updated = 0
    birds = Bird.query.order_by(Bird.id.asc()).all()
    for b in birds:
        changed = False
        if (not b.season) or (str(b.season).strip() == ""):
            b.season = random.choice(seasons)
            changed = True
        if (not b.conservation_status) or (str(b.conservation_status).strip() == ""):
            # Bias to mostly LC/NT, with some VU/EN/CR
            b.conservation_status = random.choices(
                statuses,
                weights=[60, 15, 12, 8, 5],
                k=1,
            )[0]
            changed = True
        if changed:
            updated += 1
        if updated >= max_updates:
            break

    if updated:
        db.session.commit()


def _seed_recognitions(
    target_new_rows: int = 1500,
    days: int = 90,
    recognized_ratio: float = 0.78,
) -> dict:
    users = User.query.filter(User.role == "user").all()
    birds = Bird.query.all()

    if not users:
        users = _ensure_demo_users(30)
    if not birds:
        raise RuntimeError("No birds found. Please seed birds first (init_db.py).")

    now = datetime.utcnow()

    added = 0
    for i in range(target_new_rows):
        created_at = now - timedelta(
            days=random.randint(0, max(0, days - 1)),
            seconds=random.randint(0, 24 * 3600 - 1),
        )

        user = random.choice(users)

        is_recognized = random.random() < recognized_ratio
        bird_id = None
        confidence = None

        if is_recognized:
            bird = random.choice(birds)
            bird_id = bird.id
            # bias toward higher confidence
            confidence = max(0.0, min(1.0, random.gauss(mu=0.72, sigma=0.12)))
        else:
            # unrecognized/low confidence
            confidence = max(0.0, min(1.0, random.gauss(mu=0.18, sigma=0.10)))
            if confidence >= 0.30:
                # sometimes a low-confidence prediction still has a bird_id
                bird = random.choice(birds)
                bird_id = bird.id

        rr = RecognitionResult(
            user_id=user.id,
            image_path=f"uploads/demo_seed/{created_at.strftime('%Y%m%d')}_{user.id}_{i}.jpg",
            bird_id=bird_id,
            confidence=float(confidence) if confidence is not None else None,
            model_id=None,
            created_at=created_at,
        )
        db.session.add(rr)
        added += 1

    db.session.commit()

    return {
        "added": added,
        "days": days,
        "recognized_ratio": recognized_ratio,
    }


def main() -> None:
    random.seed(42)

    with app.app_context():
        _ensure_demo_users(30)
        _fill_bird_fields()
        result = _seed_recognitions(target_new_rows=1500, days=90)

        total_users = User.query.filter(User.role == "user").count()
        total_birds = Bird.query.count()
        total_recogs = RecognitionResult.query.count()

        print("[OK] Seeded demo statistics data")
        print(f"  Users: {total_users}")
        print(f"  Birds: {total_birds}")
        print(f"  RecognitionResults: {total_recogs} (+{result['added']})")


if __name__ == "__main__":
    main()
