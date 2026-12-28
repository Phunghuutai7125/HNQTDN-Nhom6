from collections import defaultdict
from datetime import datetime, time
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError


class QlkdDashboard(models.AbstractModel):
    _name = "qlkd.dashboard"
    _description = "DNU Management Dashboard"

    @api.model
    def get_dashboard_data(self):
        if not self.env.user.has_group("base.group_system"):
            raise AccessError(self.env._("Only system administrators can view this dashboard."))

        today = fields.Date.today()
        month_start = datetime.combine(today.replace(day=1), time.min)
        month_start_string = fields.Datetime.to_string(month_start)
        current_month = today.replace(day=1)
        first_month = current_month - relativedelta(months=11)
        next_month = current_month + relativedelta(months=1)
        monthly = {}
        for offset in range(12):
            month = first_month + relativedelta(months=offset)
            key = month.strftime("%Y-%m")
            monthly[key] = {
                "key": key,
                "label": f"T{month.month}",
                "revenue": 0.0,
                "orders": 0,
                "customers": 0,
                "contracts": 0,
            }

        start_datetime = fields.Datetime.to_string(
            datetime.combine(first_month, time.min)
        )
        end_datetime = fields.Datetime.to_string(
            datetime.combine(next_month, time.min)
        )
        customers = self.env["customer"].sudo()
        employees = self.env["nhan_vien"].sudo()
        leads = self.env["crm.lead"].sudo()
        orders = self.env["sale.order"].sudo()
        tasks = self.env["project_task"].sudo()
        interactions = self.env["crm_interact"].sudo()
        contracts = self.env["contract"].sudo()
        feedback = self.env["feedback"].sudo()

        def month_key(value):
            return fields.Date.to_date(value).strftime("%Y-%m")

        for month, count in customers._read_group(
            [
                ("create_date", ">=", start_datetime),
                ("create_date", "<", end_datetime),
            ],
            groupby=["create_date:month"],
            aggregates=["__count"],
        ):
            if month:
                monthly[month_key(month)]["customers"] = count

        for month, revenue, count in orders._read_group(
            [
                ("state", "in", ("sale", "done")),
                ("date_order", ">=", start_datetime),
                ("date_order", "<", end_datetime),
            ],
            groupby=["date_order:month"],
            aggregates=["amount_total:sum", "__count"],
        ):
            if month:
                point = monthly[month_key(month)]
                point["revenue"] = revenue or 0.0
                point["orders"] = count

        for month, count in contracts._read_group(
            [
                ("start_date", ">=", first_month),
                ("start_date", "<", next_month),
            ],
            groupby=["start_date:month"],
            aggregates=["__count"],
        ):
            if month:
                monthly[month_key(month)]["contracts"] = count

        opportunities = leads.search([
            ("type", "=", "opportunity"),
            ("probability", "<", 100),
        ])
        pipeline = defaultdict(lambda: {"count": 0, "revenue": 0.0})
        for lead in opportunities:
            stage_name = lead.stage_id.name or self.env._("Unassigned")
            pipeline[stage_name]["count"] += 1
            pipeline[stage_name]["revenue"] += lead.expected_revenue or 0.0

        confirmed_orders = orders.search([("state", "in", ("sale", "done"))])
        revenue = sum(confirmed_orders.mapped("amount_total"))
        monthly_revenue = sum(
            confirmed_orders.filtered(
                lambda order: order.date_order and order.date_order >= month_start
            ).mapped("amount_total")
        )

        sales_by_user = defaultdict(lambda: {"name": "", "revenue": 0.0, "orders": 0})
        for order in confirmed_orders:
            user = order.user_id
            if not user:
                continue
            entry = sales_by_user[user.id]
            entry["name"] = user.name
            entry["revenue"] += order.amount_total
            entry["orders"] += 1
        top_sales = sorted(
            sales_by_user.values(),
            key=lambda item: item["revenue"],
            reverse=True,
        )[:5]

        employee_status_counts = dict(employees._read_group(
            [],
            groupby=["employment_status"],
            aggregates=["__count"],
        ))
        customer_type_counts = dict(customers._read_group(
            [("active", "=", True)],
            groupby=["customer_type"],
            aggregates=["__count"],
        ))
        contract_status_counts = dict(contracts._read_group(
            [],
            groupby=["state"],
            aggregates=["__count"],
        ))
        feedback_rating_counts = dict(feedback._read_group(
            [],
            groupby=["rating"],
            aggregates=["__count"],
        ))

        recent_interactions = interactions.search(
            [],
            order="date desc, id desc",
            limit=6,
        )
        return {
            "today": fields.Date.to_string(today),
            "customers": {
                "total": customers.search_count([("active", "=", True)]),
                "new_month": customers.search_count([
                    ("create_date", ">=", month_start_string),
                ]),
            },
            "monthly": list(monthly.values()),
            "current_year": today.year,
            "employee_status": [
                {
                    "key": key,
                    "label": label,
                    "value": employee_status_counts.get(key, 0),
                }
                for key, label in (
                    ("active", "Đang làm việc"),
                    ("on_leave", "Nghỉ phép"),
                    ("inactive", "Đã nghỉ việc"),
                )
            ],
            "customer_types": [
                {
                    "key": key,
                    "label": label,
                    "value": customer_type_counts.get(key, 0),
                }
                for key, label in (
                    ("individual", "Cá nhân"),
                    ("company", "Công ty"),
                )
            ],
            "contract_status": [
                {
                    "key": key,
                    "label": label,
                    "value": contract_status_counts.get(key, 0),
                }
                for key, label in (
                    ("draft", "Nháp / Chờ ký"),
                    ("active", "Đang hoạt động"),
                    ("ended", "Đã kết thúc"),
                )
            ],
            "feedback_ratings": [
                {
                    "key": str(rating),
                    "label": f"{rating} sao",
                    "value": feedback_rating_counts.get(str(rating), 0),
                }
                for rating in range(1, 6)
            ],
            "opportunities": {
                "open": len(opportunities),
                "expected_revenue": sum(opportunities.mapped("expected_revenue")),
                "pipeline": [
                    {"name": name, **values}
                    for name, values in sorted(
                        pipeline.items(),
                        key=lambda item: item[1]["revenue"],
                        reverse=True,
                    )
                ],
            },
            "sales": {
                "orders": len(confirmed_orders),
                "revenue": revenue,
                "monthly_revenue": monthly_revenue,
                "top_performers": top_sales,
            },
            "employees": {
                "total": employees.search_count([]),
                "active": employees.search_count([("employment_status", "=", "active")]),
            },
            "tasks": {
                "overdue": tasks.search_count([
                    ("deadline", "<", today),
                    ("state", "!=", "done"),
                ]),
            },
            "interactions": [
                {
                    "customer": interaction.customer_id.customer_name,
                    "employee": interaction.employee_id.ho_va_ten or "",
                    "type": interaction.interaction_type,
                    "date": fields.Datetime.to_string(interaction.date),
                    "note": interaction.note or "",
                }
                for interaction in recent_interactions
            ],
            "currency": self.env.company.currency_id.symbol,
        }
