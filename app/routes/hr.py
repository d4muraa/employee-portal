from flask import Blueprint, render_template

from app import db
from app.models import Payslip, User, EmployeeProfile
from app.utils.audit import log_action
from app.utils.decorators import role_required

hr_bp = Blueprint("hr", __name__)


@hr_bp.route("/hr/payslips")
@role_required("hr")
def list_payslips():
    rows = (
        db.session.query(Payslip, EmployeeProfile.display_name, User.username)
        .join(User, Payslip.user_id == User.id)
        .outerjoin(EmployeeProfile, EmployeeProfile.user_id == User.id)
        .order_by(Payslip.id.desc())
        .all()
    )
    log_action("payslip.list_all", "success", object_type="payslip")
    return render_template("hr_payslips.html", payslips=rows)