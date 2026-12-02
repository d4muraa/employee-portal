from flask import Blueprint, render_template

from app.models import Payslip
from app.utils.audit import log_action
from app.utils.decorators import role_required

hr_bp = Blueprint("hr", __name__)


@hr_bp.route("/hr/payslips")
@role_required("hr")
def list_payslips():
    payslips = Payslip.query.order_by(Payslip.id.desc()).all()
    log_action("payslip.list_all", "success", object_type="payslip")
    return render_template("hr_payslips.html", payslips=payslips)