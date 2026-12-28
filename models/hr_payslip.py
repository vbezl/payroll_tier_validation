# Copyright 2020 Partner Guest House
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, models
from odoo.exceptions import ValidationError

from .inherited_models_tier_review import PAYROLL_REVIEW_DECISION


class HrPayslip(models.Model):
    _name = "hr.payslip"
    _inherit = ["hr.payslip", "tier.validation"]
    _state_from = ["draft", "verify"]
    _state_to = ["done"]

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.context.get("default_state") == "done" or any(
            vals.get("state") == "done" for vals in vals_list
        ):
            raise ValidationError(_("Create a draft payslip and confirm it after calculation."))
        if "default_validation_status" in self.env.context or any(
            "validation_status" in vals for vals in vals_list
        ):
            raise ValidationError(_("The validation status is computed from payslip reviews."))
        return super().create(vals_list)

    def write(self, vals):
        if "validation_status" in vals:
            raise ValidationError(_("The validation status is computed from payslip reviews."))
        return super().write(vals)

    def _reviews_approved(self):
        self.ensure_one()
        approved_states = self._validated_states()
        return bool(self.review_ids) and all(
            review.status in approved_states for review in self.review_ids
        )

    def _check_reviewed_lines(self):
        if self.filtered(lambda slip: slip._reviews_approved()):
            raise ValidationError(_("Restart validation before changing approved payslip lines."))

    def request_validation(self):
        reviews = super().request_validation()
        for slip in self:
            if slip.review_ids.filtered(lambda review: review.status == "waiting"):
                slip.review_ids._compute_can_review()
        self.invalidate_recordset(["need_validation"])
        return reviews

    def _validate_tier(self, tiers=False):
        # An empty selection means the current user has no eligible tier.
        if tiers is not False and not tiers:
            return
        # OCA also builds review recordsets from the payslip environment.
        slip = self.with_context(payroll_review_decision=PAYROLL_REVIEW_DECISION)
        reviews = (tiers or slip.review_ids).with_env(slip.env)
        return super(HrPayslip, slip)._validate_tier(reviews)

    def _rejected_tier(self, tiers=False):
        if tiers is not False and not tiers:
            return
        slip = self.with_context(payroll_review_decision=PAYROLL_REVIEW_DECISION)
        reviews = (tiers or slip.review_ids).with_env(slip.env)
        return super(HrPayslip, slip)._rejected_tier(reviews)

    def _check_state_conditions(self, vals):
        if vals.get("state") == "done":
            if not self.line_ids:
                raise ValidationError(_("Compute a payslip with salary lines before confirmation."))
            if self.review_ids and not self._reviews_approved():
                raise ValidationError(_("A validation process is still open for at least one record."))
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
