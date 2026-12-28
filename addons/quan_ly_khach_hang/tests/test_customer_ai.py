from unittest.mock import patch

from odoo.addons.base.tests.common import BaseCommon
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged

from ..wizards.customer_ai_query import _validate_query_domain, validate_customer_domain


@tagged("post_install", "-at_install")
class TestCustomerAi(BaseCommon):
    _test_user_groups = ("base.group_user", "quan_ly_khach_hang.group_qlkh_manager")

    def _create_customer(self):
        return self.env["customer"].create({
            "customer_name": "AI Test Customer",
            "email": "ai-test@example.com",
            "phone": "0912345678",
        })

    def test_company_customer_rejects_invalid_tax_code(self):
        with self.assertRaisesRegex(ValidationError, "Mã số thuế phải gồm 10 hoặc 13 chữ số"):
            self.env["customer"].create({
                "customer_name": "Invalid tax code customer",
                "email": "invalid-tax@example.com",
                "phone": "0912345680",
                "customer_type": "company",
                "company_name": "Invalid Tax Ltd",
                "tax_code": "12345",
            })

    def test_contract_rejects_end_date_before_start_date(self):
        customer = self._create_customer()
        with self.assertRaisesRegex(ValidationError, "Ngày kết thúc hợp đồng"):
            self.env["contract"].create({
                "contract_id": "INVALID-DATE-CONTRACT",
                "customer_id": customer.id,
                "start_date": "2026-02-01",
                "end_date": "2026-01-31",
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

    def test_business_query_domain_supports_related_names_and_rejects_unknown_models(self):
        self.assertEqual(
            _validate_query_domain("contract", [
                ["customer_name", "ilike", "Nguyen"],
                ["end_date", "<=", "2026-12-31"],
                ["state", "=", "active"],
            ]),
            [
                ("customer_id.customer_name", "ilike", "Nguyen"),
                ("end_date", "<=", "2026-12-31"),
                ("state", "=", "active"),
            ],
        )
        with self.assertRaises(ValueError):
            _validate_query_domain("customer", [["password", "=", "secret"]])
        with self.assertRaises(ValueError):
            _validate_query_domain("res.users", [["login", "=", "admin"]])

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
        ) as generate_json:
            query.action_ask()
        self.assertIn(customer.customer_name, query.answer)
        self.assertIn("customer_name", query.generated_domain)
        self.assertIn('"valid": true', generate_json.call_args.args[1])
        self.assertIn("Do not mark a supported filter invalid", generate_json.call_args.args[1])

    def test_shared_chat_routes_customer_queries_to_the_existing_safe_query(self):
        customer = self._create_customer()
        with patch(
            "odoo.addons.dnu_ai_base.models.ai_service.DnuAiService._generate_json",
            return_value={
                "valid": True,
                "model": "customer",
                "domain": [["customer_name", "ilike", "AI Test Customer"]],
                "fields": ["customer_name", "customer_type", "customer_status"],
            },
        ):
            result = self.env["dnu.ai.chat"].ask("Tìm khách hàng thử nghiệm", "customer")

        self.assertIn(customer.customer_name, result["answer"])
        self.assertIn("customer_name", result["query"])

    def test_unsupported_question_returns_search_guidance(self):
        query = self.env["customer.ai.query"].create({
            "question": "Tóm tắt toàn bộ tình hình kinh doanh",
            "answer": "old answer",
            "generated_domain": "{}",
        })
        with patch(
            "odoo.addons.dnu_ai_base.models.ai_service.DnuAiService._generate_json",
            return_value={"valid": False, "domain": []},
        ):
            action = query.action_ask()

        self.assertIn("Tìm khách hàng tên An", query.answer)
        self.assertFalse(query.generated_domain)
        self.assertEqual(action["res_model"], "customer.ai.query")

    def test_contract_query_uses_local_records_and_keeps_model_results_local(self):
        customer = self._create_customer()
        contract = self.env["contract"].create({
            "contract_id": "AI-CONTRACT-1",
            "contract_name": "AI Test Contract",
            "customer_id": customer.id,
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
            "state": "active",
        })
        query = self.env["customer.ai.query"].create({"question": "Tìm hợp đồng thử nghiệm"})
        with patch(
            "odoo.addons.dnu_ai_base.models.ai_service.DnuAiService._generate_json",
            return_value={
                "valid": True,
                "model": "contract",
                "domain": [["contract_name", "ilike", "AI Test Contract"]],
                "fields": ["contract_id", "contract_name", "customer_name", "end_date", "state"],
            },
        ) as generate_json:
            query.action_ask()

        self.assertIn(contract.contract_id, query.answer)
        self.assertIn(customer.customer_name, query.answer)
        generate_json.assert_called_once()
        self.assertNotIn(customer.customer_name, generate_json.call_args.args[1])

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

    def test_feedback_analysis_rejects_content_over_the_prompt_limit(self):
        customer = self._create_customer()
        feedback = self.env["feedback"].create({
            "feedback_id": "AI-FB-LONG",
            "customer_id": customer.id,
            "feedback": "x" * 8001,
            "feedback_date": "2026-01-01 10:00:00",
            "rating": "5",
        })
        with patch(
            "odoo.addons.dnu_ai_base.models.ai_service.DnuAiService._generate_json"
        ) as generate_json, self.assertRaises(UserError):
            feedback.action_analyze_with_ai()
        generate_json.assert_not_called()
