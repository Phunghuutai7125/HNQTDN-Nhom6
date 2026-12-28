import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const OPEN_STATES = ["pending", "processing"];

export class DocumentDashboard extends Component {
    static template = "quan_ly_van_ban.DocumentDashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.user = useService("user");
        this.state = useState({ loading: true, error: "", data: null });
        onWillStart(() => this.load());
    }

    today() {
        const date = new Date();
        return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
    }

    dateIn(days) {
        const date = new Date();
        date.setDate(date.getDate() + days);
        return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
    }

    async load() {
        this.state.loading = true;
        this.state.error = "";
        const today = this.today();
        const openIncoming = [["state", "in", OPEN_STATES]];
        const overdueIncoming = [
            ...openIncoming,
            ["processing_deadline", "<", today],
        ];
        const urgentIncoming = [
            ...openIncoming,
            ["priority_level", "in", ["urgent", "very_urgent", "express"]],
        ];
        const myIncoming = [
            ...openIncoming,
            ["processor_id.user_id", "=", this.user.userId],
        ];
        const pendingOutgoing = [["state", "in", OPEN_STATES]];
        const dueSoon = [
            ...openIncoming,
            ["processing_deadline", "!=", false],
            ["processing_deadline", "<=", this.dateIn(7)],
        ];

        try {
            const [incoming, pendingIncoming, overdue, urgent, myIncomingCount, outgoing, pendingOutgoingCount, dueRecords] =
                await Promise.all([
                    this.orm.searchCount("document_incoming", []),
                    this.orm.searchCount("document_incoming", openIncoming),
                    this.orm.searchCount("document_incoming", overdueIncoming),
                    this.orm.searchCount("document_incoming", urgentIncoming),
                    this.orm.searchCount("document_incoming", myIncoming),
                    this.orm.searchCount("document_outgoing", []),
                    this.orm.searchCount("document_outgoing", pendingOutgoing),
                    this.orm.searchRead(
                        "document_incoming",
                        dueSoon,
                        ["name", "summary", "processing_deadline", "processor_id", "priority_level"],
                        { limit: 8, order: "processing_deadline asc, received_date asc" }
                    ),
                ]);
            this.state.data = {
                incoming,
                pendingIncoming,
                overdue,
                urgent,
                myIncoming: myIncomingCount,
                outgoing,
                pendingOutgoing: pendingOutgoingCount,
                dueRecords,
            };
        } catch (error) {
            this.state.error = error.message || "Không tải được tổng quan văn bản.";
        } finally {
            this.state.loading = false;
        }
    }

    async openList(model, name, domain = []) {
        await this.action.doAction({
            type: "ir.actions.act_window",
            name,
            res_model: model,
            views: [[false, "list"], [false, "form"]],
            domain,
        });
    }

    async createRecord(model, name) {
        await this.action.doAction({
            type: "ir.actions.act_window",
            name,
            res_model: model,
            views: [[false, "form"], [false, "list"]],
            target: "current",
        });
    }

    async openRecord(id, name) {
        await this.action.doAction({
            type: "ir.actions.act_window",
            name,
            res_model: "document_incoming",
            res_id: id,
            views: [[false, "form"]],
            target: "current",
        });
    }

    formatDate(value) {
        if (!value) {
            return "Chưa đặt hạn";
        }
        const [year, month, day] = value.slice(0, 10).split("-");
        return `${day}/${month}/${year}`;
    }

    isOverdue(value) {
        return Boolean(value) && value < this.today();
    }

    responsibleName(value) {
        return Array.isArray(value) ? value[1] : "Chưa phân công";
    }
}

registry.category("actions").add("qlvb.document_dashboard", DocumentDashboard);
