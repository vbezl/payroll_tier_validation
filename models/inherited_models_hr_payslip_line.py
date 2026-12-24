# payroll_tier_validation/models/inherited_models_hr_payslip_line.py
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, models
from odoo.exceptions import ValidationError


class InheritedHrPayslipLine(models.Model):
    _inherit = "hr.payslip.line"

    @api.model_create_multi
    def create(self, vals_list):
        default_slip_id = self.env.context.get("default_slip_id")
        slip_ids = [vals.get("slip_id", default_slip_id) for vals in vals_list]
        self.env["hr.payslip"].browse([slip_id for slip_id in slip_ids if slip_id])._check_reviewed_lines()
        return super().create(vals_list)

    def write(self, vals):
        slips = self.mapped("slip_id")
        if vals.get("slip_id"):
            slips |= self.env["hr.payslip"].browse(vals["slip_id"])
        slips._check_reviewed_lines()
        return super().write(vals)

    def unlink(self):
        self.mapped("slip_id")._check_reviewed_lines()
        return super().unlink()
