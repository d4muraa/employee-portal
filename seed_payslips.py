from sqlalchemy import func

from app import create_app, db
from app.models import Payslip, User

app = create_app()

SAMPLE_PAYSLIPS = [
    ("Daffa", "2026-10", 8000000),
    ("Daffa", "2026-11", 8000000),
    ("Budi", "2026-10", 8000000),
    ("Budi", "2026-11", 8000000),
]

with app.app_context():
    created = 0
    skipped = 0

    for username, period, amount in SAMPLE_PAYSLIPS:
        user = User.query.filter(
            func.lower(User.username) == username.strip().lower()
        ).first()
        if user is None:
            print(f"Skipped: user '{username}' not found.")
            skipped += 1
            continue

        existing = Payslip.query.filter_by(user_id=user.id, period=period).first()
        if existing is not None:
            print(f"Skipped: payslip for '{user.username}' period '{period}' already exists.")
            skipped += 1
            continue

        db.session.add(Payslip(user_id=user.id, period=period, amount=amount))
        created += 1

    db.session.commit()
    print(f"Seed complete: {created} created, {skipped} skipped.")