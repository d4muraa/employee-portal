from app import db
from app.models import LeaveRequest,User
from app.forms import today_wib

from datetime import date, timedelta


def test_employee_leave_starts_pending(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    client.post("/leave/new", data={
        "start_date": "2026-12-10",
        "end_date": "2026-12-12",
        "reason": "Family Gathering",
    })
    with app.app_context():
        leave = LeaveRequest.query.first()
        assert leave is not None
        assert leave.status == "pending"

def test_admin_cannot_approve_leave(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    make_user("root", "pw12345", "admin")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        leave = LeaveRequest(
            user_id=budi.id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            reason="Family Gathering",
        )
        db.session.add(leave)
        db.session.commit()
        leave_id = leave.id
    client.post("/login", data={"username": "root", "password": "pw12345"})
    response = client.post(f"/admin/leaves/{leave_id}/approve")
    assert response.status_code == 403

def test_hr_approval_records_decision(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    make_user("hr1", "pw12345", "hr")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        leave = LeaveRequest(
            user_id=budi.id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            reason="Family Gathering",
        )
        db.session.add(leave)
        db.session.commit()
        leave_id = leave.id
    client.post("/login", data={"username": "hr1", "password": "pw12345"})
    client.post(f"/admin/leaves/{leave_id}/approve")
    with app.app_context():
        saved = db.session.get(LeaveRequest, leave_id)
        assert saved.status == "approved"
        assert saved.approver_id is not None
        assert saved.decided_at is not None

def test_hr_can_reject_leave_with_reason(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    make_user("hr1", "pw12345", "hr")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        leave = LeaveRequest(
            user_id=budi.id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            reason="Family Gathering",
        )
        db.session.add(leave)
        db.session.commit()
        leave_id = leave.id
    client.post("/login", data={"username": "hr1", "password": "pw12345"})
    client.post(f"/admin/leaves/{leave_id}/reject", data={"reason": "All slots are filled"})
    with app.app_context():
        saved = db.session.get(LeaveRequest, leave_id)
        assert saved.status == "rejected"
        assert saved.decision_reason == "All slots are filled"
        assert saved.approver_id is not None
        assert saved.decided_at is not None

def test_employee_sees_only_own_leaves(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    make_user("sari", "pw12345", "employee")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        sari = User.query.filter_by(username="sari").first()
        db.session.add(LeaveRequest(
            user_id=budi.id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            reason="Cuti Budi",
        ))
        db.session.add(LeaveRequest(
            user_id=sari.id,
            start_date=date(2026, 12, 15),
            end_date=date(2026, 12, 16),
            reason="Cuti Sari",
        ))
        db.session.commit()
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    response = client.get("/leave")
    assert response.status_code == 200
    assert b"Cuti Budi" in response.data
    assert b"Cuti Sari" not in response.data

def test_employee_cannot_approve_leave(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    make_user("sari", "pw12345", "employee")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        leave = LeaveRequest(
            user_id=budi.id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            reason="Family Gathering",
        )
        db.session.add(leave)
        db.session.commit()
        leave_id = leave.id
    client.post("/login", data={"username": "sari", "password": "pw12345"})
    response = client.post(f"/admin/leaves/{leave_id}/approve")
    assert response.status_code == 403
    with app.app_context():
        saved = db.session.get(LeaveRequest, leave_id)
        assert saved.status == "pending"
        assert saved.approver_id is None

def test_employee_cannot_reject_leave(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    make_user("sari", "pw12345", "employee")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        leave = LeaveRequest(
            user_id=budi.id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            reason="Family Gathering",
        )
        db.session.add(leave)
        db.session.commit()
        leave_id = leave.id
    client.post("/login", data={"username": "sari", "password": "pw12345"})
    response = client.post(
        f"/admin/leaves/{leave_id}/reject",
        data={"reason": "Not allowed"},
    )
    assert response.status_code == 403
    with app.app_context():
        saved = db.session.get(LeaveRequest, leave_id)
        assert saved.status == "pending"
        assert saved.decision_reason is None

def test_hr_cannot_approve_own_leave(client, make_user, app):
    make_user("hr1", "pw12345", "hr")
    with app.app_context():
        hr = User.query.filter_by(username="hr1").first()
        leave = LeaveRequest(
            user_id=hr.id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            reason="Family Gathering",
        )
        db.session.add(leave)
        db.session.commit()
        leave_id = leave.id
    client.post("/login", data={"username": "hr1", "password": "pw12345"})
    response = client.post(f"/admin/leaves/{leave_id}/approve")
    assert response.status_code == 403
    with app.app_context():
        saved = db.session.get(LeaveRequest, leave_id)
        assert saved.status == "pending"
        assert saved.approver_id is None

def test_anonymous_cannot_approve_leave(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        leave = LeaveRequest(
            user_id=budi.id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            reason="Family Gathering",
        )
        db.session.add(leave)
        db.session.commit()
        leave_id = leave.id
    response = client.post(f"/admin/leaves/{leave_id}/approve")
    assert response.status_code in (302, 401)
    with app.app_context():
        saved = db.session.get(LeaveRequest, leave_id)
        assert saved.status == "pending"
        assert saved.approver_id is None

def test_leave_end_before_start_is_rejected(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    client.post("/leave/new", data={
        "start_date": "2026-12-12",
        "end_date": "2026-12-10",
        "reason": "Family Gathering",
    })
    with app.app_context():
        assert LeaveRequest.query.count() == 0

def test_leave_missing_dates_is_rejected(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    client.post("/leave/new", data={
        "start_date": "",
        "end_date": "",
        "reason": "Family Gathering",
    })
    with app.app_context():
        assert LeaveRequest.query.count() == 0

def test_leave_invalid_date_format_is_rejected(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    client.post("/leave/new", data={
        "start_date": "bukan-tanggal",
        "end_date": "2026-13-45",
        "reason": "Family Gathering",
    })
    with app.app_context():
        assert LeaveRequest.query.count() == 0

def test_leave_past_date_is_rejected(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    client.post("/leave/new", data={
        "start_date": "2020-01-10",
        "end_date": "2020-01-12",
        "reason": "Family Gathering",
    })
    with app.app_context():
        assert LeaveRequest.query.count() == 0

def test_double_approve_and_reject_after_approve_prevented(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    make_user("hr1", "pw12345", "hr")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        leave = LeaveRequest(
            user_id=budi.id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            reason="Family Gathering",
        )
        db.session.add(leave)
        db.session.commit()
        leave_id = leave.id

    client.post("/login", data={"username": "hr1", "password": "pw12345"})

    response1 = client.post(f"/admin/leaves/{leave_id}/approve", follow_redirects=True)
    assert response1.status_code == 200
    assert b"Pengajuan cuti disetujui." in response1.data

    response2 = client.post(f"/admin/leaves/{leave_id}/approve", follow_redirects=True)
    assert response2.status_code == 200
    assert b"Pengajuan ini sudah diproses." in response2.data

    response3 = client.post(
        f"/admin/leaves/{leave_id}/reject",
        data={"reason": "Berubah pikiran"},
        follow_redirects=True,
    )
    assert response3.status_code == 200
    assert b"Pengajuan ini sudah diproses." in response3.data

    with app.app_context():
        updated = db.session.get(LeaveRequest, leave_id)
        assert updated.status == "approved"

def test_leave_rejects_whitespace_reason(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    today = today_wib()

    res = client.post(
        "/leave/new",
        data={
            "start_date": today.isoformat(),
            "end_date": (today + timedelta(days=1)).isoformat(),
            "reason": "    ",
        },
        follow_redirects=False,
    )
    assert res.status_code == 200
    with app.app_context():
        assert LeaveRequest.query.count() == 0


def test_leave_rejects_over_30_days(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    today = today_wib()

    res = client.post(
        "/leave/new",
        data={
            "start_date": today.isoformat(),
            "end_date": (today + timedelta(days=31)).isoformat(),
            "reason": "Liburan panjang",
        },
        follow_redirects=False,
    )
    assert res.status_code == 200
    with app.app_context():
        assert LeaveRequest.query.count() == 0


def test_leave_rejects_overlapping_dates(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    today = today_wib()

    client.post(
        "/leave/new",
        data={
            "start_date": today.isoformat(),
            "end_date": (today + timedelta(days=3)).isoformat(),
            "reason": "Acara keluarga",
        },
        follow_redirects=False,
    )
    res_overlap = client.post(
        "/leave/new",
        data={
            "start_date": (today + timedelta(days=2)).isoformat(),
            "end_date": (today + timedelta(days=4)).isoformat(),
            "reason": "Cuti tambahan",
        },
        follow_redirects=False,
    )
    assert res_overlap.status_code == 200
    with app.app_context():
        assert LeaveRequest.query.count() == 1

def test_admin_cannot_reject_leave(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    make_user("root", "pw12345", "admin")
    with app.app_context():
        budi = User.query.filter_by(username="budi").first()
        leave = LeaveRequest(
            user_id=budi.id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            reason="Family Gathering",
        )
        db.session.add(leave)
        db.session.commit()
        leave_id = leave.id
    client.post("/login", data={"username": "root", "password": "pw12345"})
    response = client.post(
        f"/admin/leaves/{leave_id}/reject",
        data={"reason": "Not allowed"},
    )
    assert response.status_code == 403
    with app.app_context():
        saved = db.session.get(LeaveRequest, leave_id)
        assert saved.status == "pending"
        assert saved.decision_reason is None

def test_hr_cannot_reject_own_leave(client, make_user, app):
    make_user("hr1", "pw12345", "hr")
    with app.app_context():
        hr = User.query.filter_by(username="hr1").first()
        leave = LeaveRequest(
            user_id=hr.id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            reason="Family Gathering",
        )
        db.session.add(leave)
        db.session.commit()
        leave_id = leave.id
    client.post("/login", data={"username": "hr1", "password": "pw12345"})
    response = client.post(
        f"/admin/leaves/{leave_id}/reject",
        data={"reason": "Self reject"},
    )
    assert response.status_code == 403
    with app.app_context():
        saved = db.session.get(LeaveRequest, leave_id)
        assert saved.status == "pending"
        assert saved.decision_reason is None

def test_employee_leave_starts_pending(client, make_user, app):
    make_user("budi", "pw12345", "employee")
    client.post("/login", data={"username": "budi", "password": "pw12345"})
    today = today_wib()
    client.post("/leave/new", data={
        "start_date": (today + timedelta(days=2)).isoformat(),
        "end_date": (today + timedelta(days=4)).isoformat(),
        "reason": "Family Gathering",
    })
    with app.app_context():
        leave = LeaveRequest.query.first()
        assert leave is not None
        assert leave.status == "pending"