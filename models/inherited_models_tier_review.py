# payroll_tier_validation/models/inherited_models_tier_review.py
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, models
from odoo.exceptions import ValidationError


# Only server-side tier methods can pass this identity through the context.
PAYROLL_REVIEW_DECISION = object()
PAYROLL_REVIEW_PENDING = object()


class InheritedTierReview(models.Model):
    _inherit = "tier.review"

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            model = vals.get("model", self.env.context.get("default_model"))
            status = vals.get("status", self.env.context.get("default_status", "waiting"))
            if model == "hr.payslip" and status not in ("waiting", "pending"):
                raise ValidationError(_("A new payslip review must be waiting or pending."))
        return super().create(vals_list)

    @api.depends("definition_id.approve_sequence")
    def _compute_can_review(self):
        reviews = self.with_context(payroll_review_pending=PAYROLL_REVIEW_PENDING)
        return super(InheritedTierReview, reviews)._compute_can_review()

    def write(self, vals):
        if "status" in vals and self.env.context.get("payroll_review_decision") is not PAYROLL_REVIEW_DECISION:
            if vals.get("model") == "hr.payslip" or self.filtered(lambda review: review.model == "hr.payslip"):
                pending = (
                    self.env.context.get("payroll_review_pending") is PAYROLL_REVIEW_PENDING
                    and vals == {"status": "pending"}
                    and all(review.status in ("waiting", "pending") for review in self)
                )
                if not pending:
                    raise ValidationError(_("Use the payslip validation procedure to change its review status."))
        return super().write(vals)
