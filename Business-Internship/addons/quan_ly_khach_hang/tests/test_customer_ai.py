from unittest.mock import patch

from odoo.addons.base.tests.common import BaseCommon
from odoo.exceptions import UserError
from odoo.tests import tagged

from ..wizards.customer_ai_query import validate_customer_domain


@tagged("post_install", "-at_install")
class TestCustomerAi(BaseCommon):
    def _create_customer(self):
        return self.env["customer"].create({
            "customer_name": "AI Test Customer",
            "email": "ai-test@example.com",
            "phone": "0912345678",
        })

    def test_customer_query_domain_accepts_only_supported_filters(self):
        self.assertEqual(
            validate_customer_domain([
                ["customer_name", "ilike", "Nguyễn"],
                ["age", ">=", 18],
                ["customer_type", "=", "company"],
            ]),
            [
                ("customer_name", "ilike", "Nguyễn"),
                ("age", ">=", 18),
                ("customer_type", "=", "company"),
            ],
        )

    def test_customer_query_domain_rejects_unrestricted_fields_and_operators(self):
        for domain in (
            [["password", "=", "secret"]],
            [["customer_name", "=", {"operator": "ilike"}]],
            [["customer_type", "=", "unlisted"]],
            [["customer_name", "ilike", ""]],
            [["customer_name", ">", "Nguyễn"]],
            [["age", "ilike", "20"]],
        ):
            with self.subTest(domain=domain), self.assertRaises(ValueError):
                validate_customer_domain(domain)

    def test_query_requires_a_question(self):
        query = self.env["customer.ai.query"].create({"question": " "})
        with self.assertRaises(UserError):
            query.action_ask()

    def test_customer_query_runs_the_validated_filter_in_odoo(self):
        customer = self._create_customer()
        query = self.env["customer.ai.query"].create({"question": "Tìm khách hàng thử nghiệm"})
        with patch(
            "odoo.addons.dnu_ai_base.models.ai_service.DnuAiService._generate_json",
            return_value={
                "valid": True,
                "domain": [["customer_name", "ilike", "AI Test Customer"]],
            },
        ):
            query.action_ask()
        self.assertIn(customer.customer_name, query.answer)
        self.assertIn("customer_name", query.generated_domain)

    def test_customer_interaction_summary_is_saved_from_ai_suggestion(self):
        customer = self._create_customer()
        self.env["crm_interact"].create({
            "crm_interact_id": "AI-INT-1",
            "customer_id": customer.id,
            "interaction_type": "call",
            "date": "2026-01-01 10:00:00",
            "note": "Khách hàng cần tư vấn thêm.",
        })
        with patch(
            "odoo.addons.dnu_ai_base.models.ai_service.DnuAiService._generate_text",
            return_value="Khách hàng muốn được tư vấn thêm.",
        ):
            customer.action_summarize_interactions()
        self.assertEqual(customer.ai_interaction_summary, "Khách hàng muốn được tư vấn thêm.")

    def test_feedback_analysis_saves_suggestions_without_changing_rating(self):
        customer = self._create_customer()
        feedback = self.env["feedback"].create({
            "feedback_id": "AI-FB-1",
            "customer_id": customer.id,
            "feedback": "Dịch vụ tốt, phản hồi nhanh.",
            "feedback_date": "2026-01-01 10:00:00",
            "rating": "5",
        })
        suggestion = {
            "sentiment": "positive",
            "priority": "low",
            "summary": "Khách hàng hài lòng.",
            "suggested_response": "Cảm ơn bạn đã phản hồi.",
        }
        with patch(
            "odoo.addons.dnu_ai_base.models.ai_service.DnuAiService._generate_json",
            return_value=suggestion,
        ):
            feedback.action_analyze_with_ai()
        self.assertEqual(feedback.ai_sentiment, "positive")
        self.assertEqual(feedback.ai_priority, "low")
        self.assertEqual(feedback.rating, "5")
