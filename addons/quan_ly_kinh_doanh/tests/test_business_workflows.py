from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import new_test_user


@tagged("post_install", "-at_install")
class TestQlkdBusinessWorkflows(TransactionCase):
    def _create_customer(self):
        return self.env["customer"].create({
            "customer_name": "Workflow Customer",
            "email": "workflow-customer@example.test",
            "phone": "0912345678",
        })

    def test_crm_and_sales_records_link_to_customer_by_partner(self):
        customer = self._create_customer()
        customer.partner_id.write({"name": "Updated Workflow Customer"})
        self.assertEqual(customer.customer_name, "Updated Workflow Customer")

        lead = self.env["crm.lead"].create({
            "name": "Workflow Opportunity",
            "type": "opportunity",
            "partner_id": customer.partner_id.id,
        })
        self.assertEqual(customer.total_sale_orders, 0)
        order = self.env["sale.order"].create({
            "partner_id": customer.partner_id.id,
        })

        self.assertEqual(lead.qlkd_customer_id, customer)
        self.assertEqual(order.qlkd_customer_id, customer)
        self.assertEqual(customer.total_sale_orders, 1)

        other_partner = self.env["res.partner"].create({"name": "Other Partner"})
        order.write({"partner_id": other_partner.id})
        self.assertFalse(order.qlkd_customer_id)
        self.assertEqual(customer.total_sale_orders, 0)

    def test_confirmed_order_can_create_contract_and_deployment_task(self):
        customer = self._create_customer()
        order = self.env["sale.order"].create({
            "partner_id": customer.partner_id.id,
        })
        order.write({"state": "sale"})

        action = order.action_qlkd_create_contract()
        contract = self.env["contract"].with_context(**action["context"]).create({
            "start_date": fields.Date.today(),
            "end_date": fields.Date.today() + timedelta(days=30),
        })
        self.assertEqual(contract.sale_order_id, order)

        with patch.object(
            type(self.env["ir.config_parameter"]),
            "get_str",
            return_value=False,
        ):
            contract.action_ky_ket_hop_dong()

        task = self.env["project_task"].search(
            [("contract_id", "=", contract.id)],
            limit=1,
        )
        self.assertEqual(task.sale_order_id, order)

    def test_dashboard_is_restricted_to_system_administrators(self):
        user = new_test_user(
            self.env,
            "dashboard-no-admin",
            groups="base.group_user",
        )
        dashboard = self.env["qlkd.dashboard"].with_user(user)

        with self.assertRaises(AccessError):
            dashboard.get_dashboard_data()

    def test_dashboard_returns_chart_series_and_distributions(self):
        customer = self._create_customer()
        employee = self.env["nhan_vien"].create({
            "ma_dinh_danh": "dashboard-chart-employee",
            "ho_ten_dem": "Dashboard",
            "ten": "Employee",
            "employment_status": "active",
        })
        self.env["contract"].create({
            "contract_id": "dashboard-chart-contract",
            "contract_name": "Dashboard contract",
            "customer_id": customer.id,
            "start_date": fields.Date.today(),
            "end_date": fields.Date.today() + timedelta(days=30),
            "state": "active",
        })
        self.env["feedback"].create({
            "feedback_id": "dashboard-chart-feedback",
            "customer_id": customer.id,
            "feedback": "Dashboard feedback",
            "feedback_date": fields.Datetime.now(),
            "rating": "4",
        })
        self.env["sale.order"].create({
            "partner_id": customer.partner_id.id,
        }).write({"state": "sale"})

        data = self.env["qlkd.dashboard"].get_dashboard_data()

        self.assertEqual(len(data["monthly"]), 12)
        current_month = next(
            month for month in data["monthly"]
            if month["key"] == fields.Date.today().strftime("%Y-%m")
        )
        self.assertGreaterEqual(current_month["customers"], 1)
        self.assertGreaterEqual(current_month["orders"], 1)
        self.assertGreaterEqual(current_month["contracts"], 1)
        self.assertIn(
            employee.employment_status,
            {item["key"] for item in data["employee_status"]},
        )
        self.assertGreaterEqual(
            next(item["value"] for item in data["feedback_ratings"] if item["key"] == "4"),
            1,
        )
