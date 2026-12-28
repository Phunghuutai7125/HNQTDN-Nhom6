import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class DnuAiChatWidget extends Component {
    static template = "dnu_ai_base.ChatWidget";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = proxy({
            open: false,
            loading: false,
            scopes: [],
            scope: "",
            apiConfigured: false,
            canConfigureApi: false,
            question: "",
            messages: [],
            businessMode: "query",
            coachingLeads: [],
            coachingLeadId: "",
            coachingWizardId: false,
            promptPreview: "",
            bootstrapError: "",
        });

        onWillStart(async () => {
            try {
                await this.refreshContext();
                if (this.state.scopes.length) {
                    this.state.scope = this.state.scopes[0].id;
                    this.state.messages.push({
                        role: "assistant",
                        text: "Chào bạn! Chọn Nhân sự, Khách hàng hoặc Kinh doanh rồi đặt câu hỏi. AI sẽ lọc dữ liệu trong Odoo theo quyền hiện tại của bạn.",
                    });
                }
            } catch (error) {
                this.state.bootstrapError = this._errorMessage(error);
            }
        });

    }

    async refreshContext() {
        const context = await this.orm.call("dnu.ai.chat", "get_chat_context", []);
        this.state.scopes = context.scopes;
        this.state.apiConfigured = context.api_configured;
        this.state.canConfigureApi = context.can_configure_api;
        if (!this.state.scopes.some((scope) => scope.id === this.state.scope)) {
            this.state.scope = this.state.scopes[0]?.id || "";
        }
    }

    _errorMessage(error) {
        return error?.data?.message || error?.message || "Không thể hoàn thành yêu cầu AI.";
    }

    async ask() {
        const question = this.state.question.trim();
        if (!question || !this.state.scope || this.state.loading) {
            return;
        }
        this.state.messages.push({ role: "user", text: question });
        this.state.question = "";
        this.state.loading = true;
        try {
            const result = await this.orm.call("dnu.ai.chat", "ask", [
                question,
                this.state.scope,
            ]);
            this.state.messages.push({
                role: "assistant",
                text: result.answer,
                query: result.query,
            });
        } catch (error) {
            this.state.messages.push({
                role: "assistant",
                text: this._errorMessage(error),
                error: true,
            });
        } finally {
            this.state.loading = false;
        }
    }

    onQuestionKeydown(event) {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            this.ask();
        }
    }

    async selectBusinessMode(mode) {
        this.state.businessMode = mode;
        this.state.coachingWizardId = false;
        this.state.promptPreview = "";
        if (mode !== "coach" || this.state.coachingLeads.length) {
            return;
        }
        this.state.loading = true;
        try {
            this.state.coachingLeads = await this.orm.call(
                "dnu.ai.chat",
                "get_coaching_leads",
                []
            );
        } catch (error) {
            this.state.messages.push({
                role: "assistant",
                text: this._errorMessage(error),
                error: true,
            });
        } finally {
            this.state.loading = false;
        }
    }

    async prepareCoaching() {
        if (!this.state.coachingLeadId || this.state.loading) {
            return;
        }
        this.state.loading = true;
        try {
            const preview = await this.orm.call(
                "dnu.ai.chat",
                "prepare_coaching",
                [Number(this.state.coachingLeadId)]
            );
            this.state.coachingWizardId = preview.wizard_id;
            this.state.promptPreview = preview.prompt_preview;
        } catch (error) {
            this.state.messages.push({
                role: "assistant",
                text: this._errorMessage(error),
                error: true,
            });
        } finally {
            this.state.loading = false;
        }
    }

    async sendCoaching() {
        if (!this.state.coachingWizardId || this.state.loading) {
            return;
        }
        this.state.loading = true;
        try {
            const result = await this.orm.call(
                "dnu.ai.chat",
                "send_coaching",
                [this.state.coachingWizardId, this.state.promptPreview]
            );
            this.state.messages.push({
                role: "assistant",
                text: result.answer,
                coachingWizardId: result.wizard_id,
            });
            this.state.coachingWizardId = false;
            this.state.promptPreview = "";
        } catch (error) {
            this.state.messages.push({
                role: "assistant",
                text: this._errorMessage(error),
                error: true,
            });
        } finally {
            this.state.loading = false;
        }
    }

    async decideCoaching(message, decision) {
        if (!message.coachingWizardId || this.state.loading) {
            return;
        }
        this.state.loading = true;
        try {
            await this.orm.call("dnu.ai.chat", "decide_coaching", [
                message.coachingWizardId,
                decision,
            ]);
            message.decision = decision;
        } catch (error) {
            this.state.messages.push({
                role: "assistant",
                text: this._errorMessage(error),
                error: true,
            });
        } finally {
            this.state.loading = false;
        }
    }

    async testConnection() {
        this.state.loading = true;
        try {
            const result = await this.orm.call("dnu.ai.chat", "test_connection", []);
            this.state.messages.push({
                role: "assistant",
                text: result.message,
            });
            await this.refreshContext();
        } catch (error) {
            this.state.messages.push({
                role: "assistant",
                text: this._errorMessage(error),
                error: true,
            });
        } finally {
            this.state.loading = false;
        }
    }

    async openAiSettings() {
        await this.action.doAction({
            type: "ir.actions.act_window",
            name: "Cấu hình AI",
            res_model: "res.config.settings",
            views: [[false, "form"]],
            target: "current",
            context: { module: "quan_ly_kinh_doanh" },
        });
    }
}

registry.category("main_components").add("dnu_ai_base.ChatWidget", {
    Component: DnuAiChatWidget,
});
