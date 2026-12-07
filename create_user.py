from getpass import getpass
from sqlalchemy import func

from app import create_app, db
from app.models import EmployeeProfile, User

app = create_app()

with app.app_context():
    username = input("Username: ").strip().lower()
    if not username:
        raise SystemExit("Error: Username cannot be empty.")

    if User.query.filter(func.lower(User.username) == username).first() is not None:
        raise SystemExit(f"Error: User '{username}' already exists.")

    password = getpass("Password: ")
    role = (input("Role (employee/hr/admin) [employee]: ").strip() or "employee").lower()

    if role not in ("employee", "hr", "admin"):
        raise SystemExit("Invalid role.")
    if not password or len(password) < 8:
        raise SystemExit("Error: Password must be at least 8 characters long.")

    display_name = input(f"Display name [{username}]: ").strip() or username
    department = input("Department (optional): ").strip() or None

    user = User(username=username, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    profile = EmployeeProfile(
        user_id=user.id,
        display_name=display_name,
        department=department,
    )
    db.session.add(profile)
    db.session.commit()
    print(f"User '{username}' and profile created with role '{role}'.")