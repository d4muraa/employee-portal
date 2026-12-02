from flask import Blueprint

from app.utils.decorators import role_required

hr_bp = Blueprint("hr", __name__)


@hr_bp.route("/hr/payslips")
@role_required("hr")
def list_payslips():
    return "HR payslips"