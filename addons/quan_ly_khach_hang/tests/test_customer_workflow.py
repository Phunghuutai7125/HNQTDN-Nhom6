from odoo import fields
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import new_test_user


@tagged("post_install", "-at_install")
class TestCustomerWorkflow(TransactionCase):
    def test_qlkh_manager_can_create_and_update_customer_partner(self):
        user = new_test_user(
            self.env,
            "customer-workflow-manager",
            groups="base.group_user,quan_ly_khach_hang.group_qlkh_manager",
        )
        customer = self.env["customer"].with_user(user).create({
            "customer_name": "Managed Customer",
            "email": "managed-customer@example.test",
            "phone": "0912345678",
        })

        customer.with_user(user).write({"customer_name": "Updated Managed Customer"})
        customer = customer.with_user(user)

        self.assertEqual(customer.partner_id.name, "Updated Managed Customer")
        self.assertGreaterEqual(customer.total_sale_orders, 0)
        self.assertGreaterEqual(customer.total_amount, 0)
    def test_hr_employee_can_be_linked_to_one_odoo_user(self):
        user = new_test_user(
            self.env,
            "hr-workflow-user",
            groups="base.group_user",
        )
        employee = self.env["nhan_vien"].create({
            "ma_dinh_danh": "HR-WORKFLOW-1",
            "ho_ten_dem": "Workflow",
            "ten": "Employee",
            "user_id": user.id,
        })

        self.assertEqual(employee.user_id, user)
        self.assertEqual(employee.employment_status, "active")
        self.assertEqual(employee.company_id, self.env.company)

    def test_follow_up_interaction_creates_task_and_completion_updates_state(self):
        customer = self.env["customer"].create({
            "customer_name": "Follow-up Customer",
            "email": "follow-up-customer@example.test",
            "phone": "0912345678",
        })
        interaction = self.env["crm_interact"].create({
            "crm_interact_id": "TEST-FOLLOW-UP-1",
            "customer_id": customer.id,
            "interaction_type": "call",
            "date": fields.Datetime.now(),
            "next_action_date": fields.Date.today(),
            "next_action_note": "Call the customer again",
        })
        task = self.env["project_task"].search(
            [("source_interaction_id", "=", interaction.id)],
            limit=1,
        )

        self.assertTrue(task)
        self.assertEqual(task.name, "Call the customer again")
        self.assertEqual(task.customer_id, customer)

        task.action_mark_done()
        self.assertEqual(task.state, "done")
        self.assertEqual(task.actual_completion_date, fields.Date.today())
