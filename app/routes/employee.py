from flask import Blueprint, abort, request, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app import db
from app.forms import LeaveForm, ProfileForm
from app.models import EmployeeProfile, LeaveRequest, Payslip
from app.utils.audit import log_action

employee_bp = Blueprint("employee", __name__)


@employee_bp.route("/payslip/<int:payslip_id>")
@login_required
def payslip(payslip_id):
    slip = Payslip.query.filter_by(
        id=payslip_id, user_id=current_user.id
    ).first()
    if slip is None:
        log_action(
            "payslip.read",
            "denied",
            object_type="payslip",
            object_id=str(payslip_id),
            reason_code="not_found_or_not_owner",
            http_status=404,
        )
        abort(404)
    log_action(
        "payslip.read",
        "success",
        object_type="payslip",
        object_id=str(slip.id),
        http_status=200,
    )
    return render_template("payslip_detail.html", slip=slip)


@employee_bp.route("/leave/new", methods=["GET", "POST"])
@login_required
def new_leave():
    form = LeaveForm()
    if form.validate_on_submit():
        overlapping = LeaveRequest.query.filter(
            LeaveRequest.user_id == current_user.id,
            LeaveRequest.status.in_(["pending", "approved"]),
            LeaveRequest.start_date <= form.end_date.data,
            LeaveRequest.end_date >= form.start_date.data,
        ).first()
        if overlapping is not None:
            log_action(
                "leave.create",
                "denied",
                object_type="leave_request",
                object_id=str(overlapping.id),
                reason_code="overlapping_dates",
                http_status=200,
            )
            flash("Tanggal cuti bertabrakan dengan pengajuan yang masih aktif atau sudah disetujui.")
            return render_template("leave_form.html", form=form)
        leave = LeaveRequest(
            user_id=current_user.id,
            start_date=form.start_date.data,
            end_date=form.end_date.data,
            reason=form.reason.data,
        )
        db.session.add(leave)
        db.session.commit()
        log_action(
            "leave.submit",
            "success",
            object_type="leave_request",
            object_id=str(leave.id),
            http_status=302,
        )
        flash("Pengajuan cuti terkirim.")
        return redirect(url_for("home"))
    return render_template("leave_form.html", form=form)

@employee_bp.route("/leave")
@login_required
def my_leaves():
    leaves = (
        LeaveRequest.query.filter_by(user_id=current_user.id)
        .order_by(LeaveRequest.id.desc())
        .all()
    )
    return render_template("leave_mine.html", leaves=leaves)

@employee_bp.route("/profile", methods=["GET", "POST"])
@login_required
def my_profile():
    profile = EmployeeProfile.query.filter_by(user_id=current_user.id).first()
    form = ProfileForm(obj=profile)
    if profile is not None and form.validate_on_submit():
        profile.display_name = form.display_name.data.strip()
        db.session.commit()
        log_action(
            "profile.update",
            "success",
            object_type="employee_profile",
            object_id=str(profile.id),
        )
        flash("Profil diperbarui.")
        return redirect(url_for("employee.my_profile"))
    if request.method == "GET":
        log_action(
            "profile.view",
            "success",
            object_type="employee_profile",
            object_id=str(profile.id) if profile is not None else str(current_user.id),
            http_status=200,
        )
    return render_template("profile.html", profile=profile, form=form)

@employee_bp.route("/payslips")
@login_required
def my_payslips():
    payslips = (
        Payslip.query.filter_by(user_id=current_user.id)
        .order_by(Payslip.period.desc())
        .all()
    )
    return render_template("payslip_list.html", payslips=payslips)