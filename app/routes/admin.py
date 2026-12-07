from datetime import datetime, timezone

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import db
from app.models import EmployeeProfile, LeaveRequest, User
from app.utils.audit import log_action
from app.utils.decorators import role_required

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/admin")
@role_required("admin")
def dashboard():
    return render_template("admin_dashboard.html")


@admin_bp.route("/admin/leaves")
@role_required("hr", "admin")
def list_leaves():
    leaves = (
        db.session.query(LeaveRequest, EmployeeProfile.display_name, User.username)
        .join(User, LeaveRequest.user_id == User.id)
        .outerjoin(EmployeeProfile, EmployeeProfile.user_id == User.id)
        .order_by(LeaveRequest.id.desc())
        .all()
    )
    log_action("leave.list_all", "success", http_status=200)
    return render_template("leave_list.html", leaves=leaves)


@admin_bp.route("/admin/leaves/<int:leave_id>/approve", methods=["POST"])
@role_required("hr")
def approve_leave(leave_id):
    leave = db.session.get(LeaveRequest, leave_id)
    if leave is None:
        abort(404)
    if leave.user_id == current_user.id:
        log_action(
            "leave.approve",
            "denied",
            object_type="leave_request",
            object_id=str(leave.id),
            reason_code="self_approval",
            http_status=403,
        )
        abort(403)

    now = datetime.now(timezone.utc)
    result = db.session.execute(
        db.update(LeaveRequest)
        .where(LeaveRequest.id == leave_id, LeaveRequest.status == "pending")
        .values(status="approved", approver_id=current_user.id, decided_at=now)
    )
    db.session.commit()

    if result.rowcount == 0:
        log_action(
            "leave.approve",
            "denied",
            object_type="leave_request",
            object_id=str(leave.id),
            reason_code="not_pending",
            http_status=302,
            old_status=leave.status,
        )
        flash("Pengajuan ini sudah diproses.")
        return redirect(url_for("admin.list_leaves"))

    log_action(
        "leave.approve",
        "success",
        object_type="leave_request",
        object_id=str(leave_id),
        http_status=302,
        old_status="pending",
        new_status="approved",
    )
    flash("Pengajuan cuti disetujui.")
    return redirect(url_for("admin.list_leaves"))


@admin_bp.route("/admin/leaves/<int:leave_id>/reject", methods=["POST"])
@role_required("hr")
def reject_leave(leave_id):
    leave = db.session.get(LeaveRequest, leave_id)
    if leave is None:
        abort(404)
    if leave.user_id == current_user.id:
        log_action(
            "leave.reject",
            "denied",
            object_type="leave_request",
            object_id=str(leave.id),
            reason_code="self_decision",
            http_status=403,
        )
        abort(403)

    reason = request.form.get("reason", "").strip()
    if not reason:
        flash("Alasan penolakan wajib diisi.")
        return redirect(url_for("admin.list_leaves"))

    now = datetime.now(timezone.utc)
    result = db.session.execute(
        db.update(LeaveRequest)
        .where(
            LeaveRequest.id == leave_id,
            LeaveRequest.status == "pending",
        )
        .values(
            status="rejected",
            approver_id=current_user.id,
            decided_at=now,
            decision_reason=reason[:255],
        )
    )
    db.session.commit()

    if result.rowcount == 0:
        log_action(
            "leave.reject",
            "denied",
            object_type="leave_request",
            object_id=str(leave.id),
            reason_code="not_pending",
            http_status=302,
            old_status=leave.status,
        )
        flash("Pengajuan ini sudah diproses.")
        return redirect(url_for("admin.list_leaves"))

    log_action(
        "leave.reject",
        "success",
        object_type="leave_request",
        object_id=str(leave.id),
        http_status=302,
        old_status="pending",
        new_status="rejected",
    )
    flash("Pengajuan cuti ditolak.")
    return redirect(url_for("admin.list_leaves"))