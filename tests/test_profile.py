from app import db
from app.models import EmployeeProfile,User


def test_employee_sees_own_profile_only(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    make_user("sari", "pw12345", "employee")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        sari = User.query.filter_by(username="sari").first()
        db.session.add(EmployeeProfile(user_id=budi.id, display_name="Budi Santoso"))
        db.session.add(EmployeeProfile(user_id=sari.id, display_name="Sari Wulandari"))
        db.session.commit()
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    response = client.get("/profile")
    assert response.status_code == 200
    assert b"Budi Santoso" in response.data
    assert b"Sari Wulandari" not in response.data

def test_employee_can_update_display_name_only(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        db.session.add(
            EmployeeProfile(
            user_id=budi.id, display_name="Budi Santoso", department="Finance"
            )
        )
        db.session.commit()
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    client.post("/profile", data={"display_name": "Budi S.", "department": "Direksi"})
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        saved = EmployeeProfile.query.filter_by(user_id=budi.id).first()
        assert saved.display_name == "Budi S."
        assert saved.department == "Finance"