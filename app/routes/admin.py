from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import db
from app.utils.decorators import role_required
from app.utils.audit import log_action
from app.models import LeaveRequest, User, EmployeeProfile

from datetime import datetime, timezone

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/admin")
@role_required("admin")
def dashboard():
    return "Admin area"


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
        )
        abort(403)
    if leave.status != "pending":
        log_action(
            "leave.approve",
            "denied",
            object_type="leave_request",
            object_id=str(leave.id),
            reason_code="not_pending",
        )
        flash("Pengajuan ini sudah diproses.")
        return redirect(url_for("admin.list_leaves"))
    leave.status = "approved"
    leave.approver_id = current_user.id
    leave.decided_at = datetime.now(timezone.utc)
    db.session.commit()
    log_action(
        "leave.approve",
        "success",
        object_type="leave_request",
        object_id=str(leave.id),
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
        )
        abort(403)
    if leave.status != "pending":
        log_action(
            "leave.reject",
            "denied",
            object_type="leave_request",
            object_id=str(leave.id),
            reason_code="not_pending",
        )
        flash("Pengajuan ini sudah diproses.")
        return redirect(url_for("admin.list_leaves"))
    reason = request.form.get("reason", "").strip()
    if not reason:
        flash("Alasan penolakan wajib diisi.")
        return redirect(url_for("admin.list_leaves"))
    leave.status = "rejected"
    leave.approver_id = current_user.id
    leave.decided_at = datetime.now(timezone.utc)
    leave.decision_reason = reason[:255]
    db.session.commit()
    log_action(
        "leave.reject",
        "success",
        object_type="leave_request",
        object_id=str(leave.id),
    )
    flash("Pengajuan cuti ditolak.")
    return redirect(url_for("admin.list_leaves"))