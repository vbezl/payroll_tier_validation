# Copyright 2020 Partner Guest House
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, models
from odoo.exceptions import ValidationError

from .inherited_models_tier_review import PAYROLL_REVIEW_DECISION


class HrPayslip(models.Model):
    _name = "hr.payslip"
    _inherit = ["hr.payslip", "tier.validation"]
    _state_from = ["draft", "verify"]
    _state_to = ["done"]

    def _check_reviewed_lines(self):
        if self.filtered(lambda slip: slip._calc_reviews_validated(slip.review_ids)):
            raise ValidationError(_("Restart validation before changing approved payslip lines."))

    def _validate_tier(self, tiers=False):
        reviews = (tiers or self.review_ids).with_context(payroll_review_decision=PAYROLL_REVIEW_DECISION)
        return super()._validate_tier(reviews)

    def _rejected_tier(self, tiers=False):
        reviews = (tiers or self.review_ids).with_context(payroll_review_decision=PAYROLL_REVIEW_DECISION)
        return super()._rejected_tier(reviews)

    def _check_state_conditions(self, vals):
        if vals.get("state") == "done" and not self.line_ids:
            raise ValidationError(_("Compute a payslip with salary lines before confirmation."))
        return super()._check_state_conditions(vals)

    def compute_sheet(self):
        if self.filtered(lambda slip: slip.state in ("done", "paid") or getattr(slip, "move_id", False)):
            raise ValidationError(_("A posted payslip cannot be recomputed."))
        if self.mapped("review_ids"):
            raise ValidationError(_("Restart validation before recomputing the payslip."))
        return super().compute_sheet()

    def action_payslip_done(self):
        if self.filtered(lambda slip: slip.state in ("done", "paid") or getattr(slip, "move_id", False)):
            raise ValidationError(_("This payslip has already been confirmed."))
        # Confirm the reviewed calculation. OCA normally recomputes on confirmation.
        reviewed = self.filtered(
            lambda slip: slip.state == "verify" and (slip.review_ids or slip.need_validation)
        )
        remaining = self - reviewed
        if reviewed:
            super(HrPayslip, reviewed.with_context(without_compute_sheet=True)).action_payslip_done()
        if remaining:
            return super(HrPayslip, remaining).action_payslip_done()
        return True
