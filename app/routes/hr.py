from flask import Blueprint, render_template

from app.models import Payslip
from app.utils.decorators import role_required

hr_bp = Blueprint("hr", __name__)


@hr_bp.route("/hr/payslips")
@role_required("hr")
def list_payslips():
    payslips = Payslip.query.order_by(Payslip.id.desc()).all()
    return render_template("hr_payslips.html", payslips=payslips)