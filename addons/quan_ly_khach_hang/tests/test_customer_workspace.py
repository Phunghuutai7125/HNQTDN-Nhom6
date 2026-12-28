from datetime import timedelta

from odoo import fields
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import new_test_user


@tagged("post_install", "-at_install")
class TestCustomerWorkspace(TransactionCase):
    def _create_customer(self):
        return self.env["customer"].create({
            "customer_name": "Workspace Test Customer",
            "email": "workspace-customer@example.test",
            "phone": "0912345678",
        })

    def test_contract_expiry_indicator_uses_current_date(self):
        today = fields.Date.today()
        contract = self.env["contract"].create({
            "contract_id": "WORKSPACE-EXPIRING",
            "contract_name": "Expiring contract",
            "customer_id": self._create_customer().id,
            "start_date": today,
            "end_date": today + timedelta(days=30),
            "state": "active",
        })

        self.assertTrue(contract.expiring_soon)

    def test_feedback_resolution_records_processing_time(self):
        started = fields.Datetime.now() - timedelta(hours=3)
        feedback = self.env["feedback"].create({
            "feedback_id": "WORKSPACE-FEEDBACK",
            "customer_id": self._create_customer().id,
            "feedback": "Workspace feedback",
            "feedback_date": started,
            "rating": "4",
        })

        feedback.action_mark_resolved()

        self.assertEqual(feedback.state, "resolved")
        self.assertTrue(feedback.resolution_date)
        self.assertGreaterEqual(feedback.processing_hours, 3)
        self.assertEqual(feedback.rating_score, 4)

    def test_campaign_roi_and_conversion_rate_are_derived(self):
        today = fields.Date.today()
        campaign = self.env["marketing_campaign"].create({
            "marketing_campaign_id": "WORKSPACE-CAMPAIGN",
            "marketing_campaign_name": "Workspace campaign",
            "start_date": today,
            "end_date": today + timedelta(days=10),
            "budget": 100,
            "attributed_revenue": 150,
            "reach": 200,
            "conversions": 20,
        })

        self.assertEqual(campaign.roi_percent, 50)
        self.assertEqual(campaign.conversion_rate, 10)

    def test_qlkh_user_can_manage_tags_without_changing_role(self):
        user = new_test_user(
            self.env,
            "workspace-tag-user",
            groups="base.group_user,quan_ly_khach_hang.group_qlkh_user",
        )

        tag = self.env["qlkh.tag"].with_user(user).create({"name": "Follow up"})

        self.assertEqual(tag.name, "Follow up")
