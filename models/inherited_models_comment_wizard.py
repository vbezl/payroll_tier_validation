# payroll_tier_validation/models/inherited_models_comment_wizard.py
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, models
from odoo.exceptions import ValidationError


class InheritedCommentWizard(models.TransientModel):
    _inherit = "comment.wizard"

    def add_comment(self):
        self.ensure_one()
        reviews = self.review_ids
        if self.res_model == "hr.payslip" or any(review.model == "hr.payslip" for review in reviews):
            if self.res_model != "hr.payslip" or not reviews or self.validate_reject not in ("validate", "reject"):
                raise ValidationError(_("Select eligible reviews for this payslip."))
            slip = self.env["hr.payslip"].browse(self.res_id).exists()
            if not slip or slip.state not in slip._state_from or reviews - slip.review_ids:
                raise ValidationError(_("Select eligible reviews for this payslip."))
            sequences = slip._get_sequences_to_approve(self.env.user)
            for review in reviews:
                bypass = self.validate_reject == "validate" and review.approve_sequence_bypass
                if (
                    review.model != slip._name
                    or review.res_id != slip.id
                    or review.status != "pending"
                    or self.env.user not in review.reviewer_ids
                    or (review.sequence not in sequences and not bypass)
                ):
                    raise ValidationError(_("Select eligible reviews for this payslip."))
        return super().add_comment()
