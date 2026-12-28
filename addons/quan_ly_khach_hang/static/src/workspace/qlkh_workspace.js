/** @odoo-module **/

import { Component, onWillDestroy, onWillStart, proxy, useProps } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { downloadFile } from "@web/core/network/download";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

const PAGE_SIZE = 60;

const FILTER_ICONS = {
    customer_type: "groups",
    income_level: "payments",
    customer_status: "toggle_on",
    gender: "wc",
    state: "tune",
    value: "payments",
    owner_id: "person",
    expiring_soon: "calendar_month",
    category: "sell",
    priority: "flag",
    tag_ids: "sell",
    period: "calendar_month",
    active: "inventory_2",
    rating: "star",
    customer_id: "business",
    nhan_vien_id: "person",
    campaign_type: "campaign",
    target_segment: "groups",
    roi: "monitoring",
};

const COLUMN_ICONS = {
    new: "inbox",
    todo: "checklist",
    in_progress: "hourglass_top",
    investigating: "manage_search",
    review: "visibility",
    resolved: "check_circle",
    done: "task_alt",
};

const SELECTION_LABELS = {
    customer_type: { individual: "Cá nhân", company: "Công ty" },
    customer_status: { new: "Mới", active: "Đang hoạt động", inactive: "Không hoạt động" },
    income_level: {
        "0-20tr": "Dưới 20 triệu",
        "20-50tr": "20–50 triệu",
        "50-70tr": "50–70 triệu",
        "70-100tr": "70–100 triệu",
        "100tr+": "Trên 100 triệu",
    },
    gender: { male: "Nam", female: "Nữ", other: "Khác" },
    state: {
        draft: "Chờ ký",
        active: "Đang hoạt động",
        ended: "Đã kết thúc",
        new: "Mới",
        in_progress: "Đang xử lý",
        investigating: "Đang xác minh",
        resolved: "Đã giải quyết",
        todo: "Cần làm",
        review: "Chờ duyệt",
        completed: "Đã kết thúc",
        scheduled: "Đã lên lịch",
        paused: "Tạm dừng",
    },
    campaign_state: {
        draft: "Bản nháp",
        scheduled: "Đã lên lịch",
        active: "Đang chạy",
        completed: "Đã kết thúc",
        paused: "Tạm dừng",
    },
    category: {
        general: "Chung",
        care: "Chăm sóc",
        commercial: "Kinh doanh",
        billing: "Thanh toán",
        risk: "Rủi ro",
        complaint: "Khiếu nại",
        suggestion: "Góp ý",
        service: "Chất lượng dịch vụ",
        compliment: "Khen ngợi",
        other: "Khác",
    },
    priority: { low: "Thấp", normal: "Bình thường", high: "Cao", urgent: "Khẩn cấp" },
    campaign_type: {
        promotion: "Khuyến mãi",
        content: "Nội dung",
        event: "Sự kiện",
        survey: "Khảo sát",
        retention: "Chăm sóc khách hàng",
        other: "Khác",
    },
    channel: {
        email: "Email",
        facebook: "Facebook",
        zalo: "Zalo",
        sms: "SMS",
        website: "Website",
        event: "Sự kiện",
        other: "Khác",
    },
    target_segment: {
        all: "Tất cả khách hàng",
        b2b: "Doanh nghiệp",
        b2c: "Cá nhân",
        vip: "Khách hàng VIP",
        new: "Khách hàng mới",
    },
};

const EXPORT_COLUMNS = {
    contract: [
        ["Mã hợp đồng", "contract_id"], ["Tên hợp đồng", "contract_name"],
        ["Dịch vụ", "service_name"], ["Khách hàng", "customer_id"],
        ["Phụ trách", "owner_id"], ["Giá trị", "contract_value"],
        ["Tiền tệ", "currency_id"], ["Ngày bắt đầu", "start_date"],
        ["Ngày kết thúc", "end_date"], ["Trạng thái", "state"],
    ],
    note: [
        ["Mã ghi chú", "note_id"], ["Tiêu đề", "note_name"], ["Khách hàng", "customer_id"],
        ["Nhân viên", "employee_id"], ["Ngày", "date"], ["Phân loại", "category"],
        ["Ưu tiên", "priority"], ["Đã ghim", "is_pinned"], ["Cần xử lý", "requires_action"],
        ["Đang hoạt động", "active"],
    ],
    feedback: [
        ["Mã phản hồi", "feedback_id"], ["Tiêu đề", "feedback_name"],
        ["Khách hàng", "customer_id"], ["Đánh giá", "rating"],
        ["Ngày phản hồi", "feedback_date"], ["Trạng thái", "state"],
        ["Ưu tiên", "priority"], ["Nhân viên", "employee_id"],
        ["Giờ xử lý", "processing_hours"],
    ],
    task: [
        ["Mã nhiệm vụ", "project_task_id"], ["Tên nhiệm vụ", "name"],
        ["Khách hàng", "customer_id"], ["Hợp đồng", "contract_id"],
        ["Người phụ trách", "nhan_vien_id"], ["Hạn xử lý", "deadline"],
        ["Trạng thái", "state"], ["Ưu tiên", "priority"], ["Quá hạn", "is_overdue"],
    ],
    campaign: [
        ["Mã chiến dịch", "marketing_campaign_id"], ["Tên chiến dịch", "marketing_campaign_name"],
        ["Loại", "campaign_type"], ["Kênh", "channel"], ["Trạng thái", "state"],
        ["Phân khúc", "target_segment"], ["Ngày bắt đầu", "start_date"],
        ["Ngày kết thúc", "end_date"], ["Ngân sách", "budget"],
        ["Doanh thu ghi nhận", "attributed_revenue"], ["Tiếp cận", "reach"],
        ["Chuyển đổi", "conversions"], ["ROI (%)", "roi_percent"],
        ["Tỷ lệ chuyển đổi (%)", "conversion_rate"],
    ],
};

const WORKSPACES = {
    customer: {
        title: "Khách hàng",
        icon: "groups",
        description: "Tập trung hồ sơ, liên hệ và trạng thái chăm sóc trên một màn hình.",
        layout: "customer",
        model: "customer",
        order: "customer_id",
        searchFields: ["customer_id", "customer_name", "email", "phone", "company_name"],
        fields: [
            "customer_id", "customer_name", "email", "phone", "address", "company_name",
            "customer_type", "income_level", "customer_status", "total_contracts", "write_date",
        ],
        filters: [
            {
                key: "customer_type",
                label: "Loại khách hàng",
                field: "customer_type",
                multiple: true,
                initial: ["individual", "company"],
                options: [
                    { value: "individual", label: "Cá nhân" },
                    { value: "company", label: "Công ty" },
                ],
            },
            {
                key: "income_level",
                label: "Mức thu nhập",
                field: "income_level",
                multiple: true,
                options: Object.entries(SELECTION_LABELS.income_level).map(([value, label]) => ({ value, label: `${label}/tháng` })),
            },
            {
                key: "customer_status",
                label: "Trạng thái",
                field: "customer_status",
                multiple: true,
                initial: ["new", "active"],
                options: [
                    { value: "new", label: "Mới" },
                    { value: "active", label: "Đang hoạt động" },
                    { value: "inactive", label: "Không hoạt động" },
                ],
            },
            {
                key: "gender",
                label: "Giới tính",
                field: "gender",
                multiple: true,
                options: Object.entries(SELECTION_LABELS.gender).map(([value, label]) => ({ value, label })),
            },
        ],
        kpis: [
            { label: "Tổng khách hàng", icon: "groups", kind: "count" },
            { label: "Đang hoạt động", icon: "check_circle", kind: "count", domain: [["customer_status", "=", "active"]], tone: "green" },
            { label: "Khách hàng mới", icon: "person_add", kind: "count", domain: [["customer_status", "=", "new"]], tone: "blue" },
            { label: "Cá nhân", icon: "person", kind: "count", domain: [["customer_type", "=", "individual"]], tone: "violet" },
        ],
    },
    contract: {
        title: "Hợp đồng",
        icon: "description",
        description: "Theo dõi giá trị, thời hạn và người phụ trách từng hợp đồng.",
        layout: "contract",
        model: "contract",
        order: "end_date",
        searchFields: ["contract_id", "contract_name", "service_name"],
        fields: [
            "contract_id", "contract_name", "service_name", "customer_id", "owner_id",
            "contract_value", "currency_id", "start_date", "end_date", "state", "expiring_soon",
        ],
        filters: [
            {
                key: "state",
                label: "Trạng thái",
                field: "state",
                options: [
                    { value: "draft", label: "Chờ ký" },
                    { value: "active", label: "Đang hoạt động" },
                    { value: "ended", label: "Đã kết thúc" },
                ],
            },
            {
                key: "value",
                label: "Giá trị hợp đồng",
                options: [
                    { value: "under_50m", label: "Dưới 50 triệu", domain: [["contract_value", "<", 50000000]] },
                    { value: "50m_200m", label: "50–200 triệu", domain: [["contract_value", ">=", 50000000], ["contract_value", "<=", 200000000]] },
                    { value: "over_200m", label: "Trên 200 triệu", domain: [["contract_value", ">", 200000000]] },
                ],
            },
            {
                key: "owner_id",
                label: "Nhân viên phụ trách",
                field: "owner_id",
                optionModel: "res.users",
                optionLabel: "name",
            },
            {
                key: "expiring_soon",
                label: "Thời hạn",
                options: [
                    { value: "soon", label: "Sắp hết hạn trong 30 ngày", domain: "contract_expiring" },
                ],
            },
        ],
        kpis: [
            { label: "Tổng giá trị", icon: "payments", kind: "sum", field: "contract_value", format: "currency", tone: "teal" },
            { label: "Đang hoạt động", icon: "description", kind: "count", domain: [["state", "=", "active"]], tone: "green" },
            { label: "Chờ ký", icon: "schedule", kind: "count", domain: [["state", "=", "draft"]], tone: "amber" },
            { label: "Sắp hết hạn", icon: "event_busy", kind: "count", domain: "contract_expiring", tone: "rose" },
        ],
    },
    note: {
        title: "Ghi chú",
        icon: "sticky_note_2",
        description: "Lưu thông tin quan trọng và nhắc việc chăm sóc khách hàng.",
        layout: "note",
        model: "note",
        order: "date desc",
        searchFields: ["note_id", "note_name", "note", "customer_id.customer_name"],
        fields: [
            "note_id", "note_name", "note", "customer_id", "employee_id", "date", "category",
            "priority", "tag_ids", "is_pinned", "requires_action", "active",
        ],
        filters: [
            {
                key: "category",
                label: "Phân loại",
                field: "category",
                options: Object.entries({
                    general: "Chung",
                    care: "Chăm sóc",
                    commercial: "Kinh doanh",
                    billing: "Thanh toán",
                    risk: "Rủi ro",
                }).map(([value, label]) => ({ value, label })),
            },
            {
                key: "priority",
                label: "Ưu tiên",
                field: "priority",
                options: Object.entries(SELECTION_LABELS.priority).map(([value, label]) => ({ value, label })),
            },
            {
                key: "tag_ids",
                label: "Thẻ",
                field: "tag_ids",
                operator: "in",
                optionModel: "qlkh.tag",
                optionLabel: "name",
            },
            {
                key: "period",
                label: "Thời gian",
                field: "date",
                datePeriod: true,
                options: [
                    { value: "today", label: "Hôm nay" },
                    { value: "week", label: "7 ngày gần đây" },
                    { value: "month", label: "Tháng này" },
                ],
            },
            {
                key: "active",
                label: "Lưu trữ",
                field: "active",
                initial: "active",
                valueMap: { active: true, archived: false },
                options: [
                    { value: "active", label: "Đang hoạt động" },
                    { value: "archived", label: "Đã lưu trữ" },
                ],
            },
        ],
        kpis: [
            { label: "Tổng ghi chú", icon: "sticky_note_2", kind: "count" },
            { label: "Đã ghim", icon: "push_pin", kind: "count", domain: [["is_pinned", "=", true]], tone: "blue" },
            { label: "Cần xử lý", icon: "notifications_active", kind: "count", domain: [["requires_action", "=", true], ["active", "=", true]], tone: "amber" },
            { label: "Đã lưu trữ", icon: "inventory_2", kind: "count", domain: [["active", "=", false]], tone: "muted" },
        ],
    },
    feedback: {
        title: "Phản hồi & khiếu nại",
        icon: "forum",
        description: "Theo dõi phản hồi, mức độ hài lòng và tiến độ xử lý.",
        layout: "feedback",
        model: "feedback",
        order: "feedback_date desc",
        searchFields: ["feedback_id", "feedback_name", "feedback", "customer_id.customer_name"],
        fields: [
            "feedback_id", "feedback_name", "feedback", "feedback_date", "customer_id",
            "rating", "rating_score", "state", "category", "priority", "employee_id",
            "response_date", "processing_hours",
        ],
        filters: [
            {
                key: "priority",
                label: "Ưu tiên",
                field: "priority",
                options: Object.entries(SELECTION_LABELS.priority).map(([value, label]) => ({ value, label })),
            },
            {
                key: "state",
                label: "Trạng thái",
                field: "state",
                options: [
                    { value: "new", label: "Mới" },
                    { value: "in_progress", label: "Đang xử lý" },
                    { value: "investigating", label: "Đang xác minh" },
                    { value: "resolved", label: "Đã giải quyết" },
                ],
            },
            {
                key: "category",
                label: "Phân loại",
                field: "category",
                options: Object.entries({
                    complaint: "Khiếu nại",
                    suggestion: "Góp ý",
                    service: "Chất lượng dịch vụ",
                    compliment: "Khen ngợi",
                    other: "Khác",
                }).map(([value, label]) => ({ value, label })),
            },
            {
                key: "rating",
                label: "Mức hài lòng",
                field: "rating",
                options: [1, 2, 3, 4, 5].map((value) => ({ value: String(value), label: `${value} sao` })),
            },
        ],
        columns: [
            { value: "new", label: "Mới tiếp nhận" },
            { value: "in_progress", label: "Đang xử lý" },
            { value: "investigating", label: "Đang xác minh" },
            { value: "resolved", label: "Đã giải quyết" },
        ],
        kpis: [
            { label: "CSAT trung bình", icon: "star", kind: "avg", field: "rating_score", format: "rating", tone: "amber" },
            { label: "Tổng phản hồi", icon: "forum", kind: "count" },
            { label: "Đang xử lý", icon: "hourglass_top", kind: "count", domain: [["state", "!=", "resolved"]], tone: "blue" },
            { label: "Giờ xử lý trung bình", icon: "hourglass_top", kind: "avg", field: "processing_hours", domain: [["state", "=", "resolved"]], format: "hours", tone: "teal" },
        ],
    },
    project_task: {
        title: "Nhiệm vụ",
        icon: "checklist",
        description: "Phân công công việc, theo dõi hạn và kiểm soát các bước hoàn thành.",
        layout: "task",
        model: "project_task",
        order: "deadline",
        searchFields: ["project_task_id", "name", "customer_id.customer_name"],
        fields: [
            "project_task_id", "name", "description", "customer_id", "contract_id", "nhan_vien_id",
            "deadline", "actual_completion_date", "state", "is_overdue", "priority", "tag_ids",
        ],
        filters: [
            {
                key: "state",
                label: "Trạng thái",
                field: "state",
                options: [
                    { value: "todo", label: "Cần làm" },
                    { value: "in_progress", label: "Đang thực hiện" },
                    { value: "review", label: "Chờ duyệt" },
                    { value: "done", label: "Hoàn thành" },
                ],
            },
            {
                key: "priority",
                label: "Ưu tiên",
                field: "priority",
                options: Object.entries(SELECTION_LABELS.priority).map(([value, label]) => ({ value, label })),
            },
            {
                key: "customer_id",
                label: "Khách hàng",
                field: "customer_id",
                optionModel: "customer",
                optionLabel: "customer_name",
            },
            {
                key: "nhan_vien_id",
                label: "Người phụ trách",
                field: "nhan_vien_id",
                optionModel: "nhan_vien",
                optionLabel: "ho_va_ten",
            },
            {
                key: "tag_ids",
                label: "Thẻ",
                field: "tag_ids",
                optionModel: "qlkh.tag",
                optionLabel: "name",
            },
        ],
        columns: [
            { value: "todo", label: "Cần làm" },
            { value: "in_progress", label: "Đang thực hiện" },
            { value: "review", label: "Chờ duyệt" },
            { value: "done", label: "Hoàn thành" },
        ],
        kpis: [
            { label: "Tổng nhiệm vụ", icon: "checklist", kind: "count" },
            { label: "Đang thực hiện", icon: "hourglass_top", kind: "count", domain: [["state", "=", "in_progress"]], tone: "blue" },
            { label: "Đến hạn hôm nay", icon: "event_available", kind: "count", domain: "task_due_today", tone: "amber" },
            { label: "Quá hạn", icon: "error", kind: "count", domain: "task_overdue", tone: "rose" },
        ],
    },
    marketing_campaign: {
        title: "Chiến dịch marketing",
        icon: "campaign",
        description: "Đo lường phạm vi tiếp cận, chuyển đổi và hiệu quả đầu tư.",
        layout: "campaign",
        model: "marketing_campaign",
        order: "start_date desc",
        searchFields: ["marketing_campaign_id", "marketing_campaign_name"],
        fields: [
            "marketing_campaign_id", "marketing_campaign_name", "campaign_type", "channel", "state",
            "target_segment", "start_date", "end_date", "budget", "attributed_revenue", "reach",
            "conversions", "roi_percent", "conversion_rate", "currency_id", "customer_ids", "nhan_vien_id",
        ],
        filters: [
            {
                key: "campaign_type",
                label: "Loại chiến dịch",
                field: "campaign_type",
                options: Object.entries(SELECTION_LABELS.campaign_type).map(([value, label]) => ({ value, label })),
            },
            {
                key: "state",
                label: "Trạng thái",
                field: "state",
                options: [
                    { value: "draft", label: "Bản nháp" },
                    { value: "scheduled", label: "Đã lên lịch" },
                    { value: "active", label: "Đang chạy" },
                    { value: "completed", label: "Đã kết thúc" },
                    { value: "paused", label: "Tạm dừng" },
                ],
            },
            {
                key: "target_segment",
                label: "Phân khúc khách hàng",
                field: "target_segment",
                options: Object.entries(SELECTION_LABELS.target_segment).map(([value, label]) => ({ value, label })),
            },
            {
                key: "roi",
                label: "Hiệu quả ROI",
                options: [
                    { value: "negative", label: "Dưới 0%", domain: [["roi_percent", "<", 0]] },
                    { value: "standard", label: "0–20%", domain: [["roi_percent", ">=", 0], ["roi_percent", "<", 20]] },
                    { value: "high", label: "Từ 20%", domain: [["roi_percent", ">=", 20]] },
                ],
            },
        ],
        kpis: [
            { label: "Tổng chiến dịch", icon: "campaign", kind: "count" },
            { label: "Đang chạy", icon: "play_circle", kind: "count", domain: [["state", "=", "active"]], tone: "green" },
            { label: "Lượt tiếp cận", icon: "visibility", kind: "sum", field: "reach", tone: "blue" },
            { label: "Chuyển đổi", icon: "monitoring", kind: "sum", field: "conversions", tone: "violet" },
        ],
    },
};

export class QlkhWorkspace extends Component {
    static template = "quan_ly_khach_hang.Workspace";
    props = useProps(standardActionServiceProps);

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.model = this.props.action.params.model;
        this.config = WORKSPACES[this.model];
        this.requestSequence = 0;
        if (!this.config) {
            throw new Error(`QLKH workspace is not configured for model "${this.model}".`);
        }

        this.state = proxy({
            loading: true,
            error: "",
            records: [],
            total: 0,
            offset: 0,
            query: "",
            filters: Object.fromEntries(
                this.config.filters.flatMap((filter) => {
                    if (filter.multiple) {
                        return [[filter.key, filter.initial || []]];
                    }
                    return filter.initial === undefined ? [] : [[filter.key, filter.initial]];
                })
            ),
            filterCounts: {},
            filterOptions: {},
            selectedIds: [],
            savedFilters: this.readSavedFilters(),
            filterName: "",
            activeSavedFilter: "",
            tagNames: {},
            canCreate: true,
        });

        onWillStart(async () => {
            let startupError = "";
            try {
                if (this.model === "marketing_campaign") {
                    this.state.canCreate = await this.orm.call(
                        "marketing_campaign",
                        "workspace_can_create",
                        []
                    );
                }
                await this.loadFilterOptions();
            } catch (error) {
                // Optional filter metadata must not prevent the workspace itself from opening.
                startupError = error.message || "Một phần bộ lọc chưa tải được.";
            }
            await this.refresh();
            if (startupError && !this.state.error) {
                this.state.error = `Không tải được một số tùy chọn bộ lọc: ${startupError}`;
            }
        });
        onWillDestroy(() => clearTimeout(this.searchTimer));
    }

    savedFiltersStorageKey() {
        return `qlkh.saved_filters.${this.model}`;
    }

    readSavedFilters() {
        try {
            const filters = JSON.parse(window.localStorage.getItem(this.savedFiltersStorageKey()) || "[]");
            return Array.isArray(filters) ? filters : [];
        } catch {
            return [];
        }
    }

    persistSavedFilters() {
        try {
            window.localStorage.setItem(this.savedFiltersStorageKey(), JSON.stringify(this.state.savedFilters));
        } catch {
            this.state.error = "Không thể lưu bộ lọc trong trình duyệt này.";
        }
    }

    onFilterNameInput(event) {
        this.state.filterName = event.target.value;
    }

    saveCurrentFilter() {
        const name = this.state.filterName.trim();
        if (!name) {
            return;
        }
        const savedFilter = {
            id: String(Date.now()),
            name,
            query: this.state.query,
            filters: JSON.parse(JSON.stringify(this.state.filters)),
        };
        this.state.savedFilters = [savedFilter, ...this.state.savedFilters].slice(0, 20);
        this.state.activeSavedFilter = savedFilter.id;
        this.state.filterName = "";
        this.persistSavedFilters();
    }

    async applySavedFilter(event) {
        const savedFilter = this.state.savedFilters.find((item) => item.id === event.target.value);
        if (!savedFilter) {
            this.state.activeSavedFilter = "";
            return;
        }
        this.state.activeSavedFilter = savedFilter.id;
        this.state.query = savedFilter.query || "";
        this.state.filters = JSON.parse(JSON.stringify(savedFilter.filters));
        await this.refresh();
    }

    deleteSavedFilter() {
        this.state.savedFilters = this.state.savedFilters.filter(
            (item) => item.id !== this.state.activeSavedFilter
        );
        this.state.activeSavedFilter = "";
        this.persistSavedFilters();
    }

    async loadFilterOptions() {
        for (const filter of this.config.filters) {
            if (!filter.optionModel) {
                continue;
            }
            const records = await this.orm.searchRead(
                filter.optionModel,
                [],
                [filter.optionLabel],
                { limit: 100, order: filter.optionLabel }
            );
            this.state.filterOptions[filter.key] = records.map((record) => ({
                value: record.id,
                label: record[filter.optionLabel],
            }));
            if (filter.optionModel === "qlkh.tag") {
                this.state.tagNames = Object.fromEntries(
                    records.map((record) => [record.id, record.name])
                );
            }
        }
        if (this.config.layout === "customer") {
            const counts = await Promise.all(
                this.config.filters.flatMap((filter) =>
                    filter.options.map(async (option) => [
                        `${filter.key}:${option.value}`,
                        await this.orm.searchCount(
                            this.model,
                            [[filter.field, "=", option.value]],
                            { context: this.ormContext() }
                        ),
                    ])
                )
            );
            this.state.filterCounts = Object.fromEntries(counts);
        }
    }

    todayString() {
        const today = new Date();
        return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
    }

    relativeDateString(daysFromToday) {
        const date = new Date();
        date.setDate(date.getDate() + daysFromToday);
        return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
    }

    metricDomain(domain) {
        if (domain === "contract_expiring") {
            return [
                ["state", "=", "active"],
                ["end_date", ">=", this.todayString()],
                ["end_date", "<=", this.relativeDateString(30)],
            ];
        }
        if (domain === "task_due_today") {
            return [["deadline", "=", this.todayString()], ["state", "!=", "done"]];
        }
        if (domain === "task_overdue") {
            return [["deadline", "<", this.todayString()], ["state", "!=", "done"]];
        }
        return domain || [];
    }

    ormContext() {
        return ["customer", "note"].includes(this.model) ? { active_test: false } : {};
    }

    async loadMetrics() {
        return Promise.all(
            this.config.kpis.map(async (kpi) => {
                const domain = this.metricDomain(kpi.domain);
                let value;
                if (kpi.kind === "count") {
                    value = await this.orm.searchCount(
                        this.model,
                        domain,
                        { context: this.ormContext() }
                    );
                } else {
                    const rows = await this.orm.call(
                        this.model,
                        "read_group",
                        [domain, [], [`${kpi.field}:${kpi.kind}`]],
                        { context: this.ormContext() }
                    );
                    value = rows[0]?.[0] || 0;
                }
                return { ...kpi, value, display: this.formatMetric(value, kpi.format) };
            })
        );
    }

    buildDomain() {
        const domain = [];
        for (const filter of this.config.filters) {
            const selected = this.state.filters[filter.key];
            if (Array.isArray(selected)) {
                if (selected.length && filter.field) {
                    domain.push([filter.field, "in", selected]);
                }
                continue;
            }
            if (selected === undefined || selected === null || selected === "") {
                continue;
            }
            const option = filter.options?.find((item) => item.value === selected);
            if (option?.domain === "contract_expiring") {
                domain.push(...this.metricDomain("contract_expiring"));
            } else if (option?.domain) {
                domain.push(...option.domain);
            } else if (filter.datePeriod) {
                domain.push(...this.datePeriodDomain(filter.field, selected));
            } else if (filter.field) {
                let value = filter.valueMap ? filter.valueMap[selected] : selected;
                if (filter.operator === "in") {
                    value = [value];
                }
                domain.push([filter.field, filter.operator || "=", value]);
            }
        }

        const query = this.state.query.trim();
        if (query) {
            const searchDomain = this.config.searchFields.map((field) => [field, "ilike", query]);
            domain.unshift(...searchDomain.slice(1).map(() => "|"), ...searchDomain);
        }
        return domain;
    }

    datePeriodDomain(field, period) {
        const today = this.todayString();
        if (period === "today") {
            return [[field, ">=", `${today} 00:00:00`], [field, "<=", `${today} 23:59:59`]];
        }
        if (period === "week") {
            return [[field, ">=", `${this.relativeDateString(-6)} 00:00:00`]];
        }
        const date = new Date();
        const firstDay = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-01`;
        return [[field, ">=", `${firstDay} 00:00:00`]];
    }

    async refresh(append = false) {
        const requestId = ++this.requestSequence;
        this.state.loading = true;
        this.state.error = "";
        const offset = append ? this.state.offset : 0;
        if (!append) {
            this.state.records = [];
            this.state.offset = 0;
            this.state.selectedIds = [];
        }
        const domain = this.buildDomain();
        try {
            const metricsRequest = this.config.layout === "customer"
                ? Promise.resolve([])
                : this.loadMetrics();
            const [records, total, metrics] = await Promise.all([
                this.orm.searchRead(this.model, domain, this.config.fields, {
                    limit: PAGE_SIZE,
                    offset,
                    order: this.config.order,
                    context: this.ormContext(),
                }),
                this.orm.searchCount(this.model, domain, { context: this.ormContext() }),
                metricsRequest,
            ]);
            if (requestId !== this.requestSequence) {
                return;
            }
            this.state.records = append ? [...this.state.records, ...records] : records;
            this.state.offset = offset + records.length;
            this.state.total = total;
            this.state.metrics = metrics;
        } catch (error) {
            if (requestId === this.requestSequence) {
                this.state.error = error.message || "Không thể tải dữ liệu QLKH.";
            }
        } finally {
            if (requestId === this.requestSequence) {
                this.state.loading = false;
            }
        }
    }

    onSearchInput(event) {
        this.state.query = event.target.value;
        this.state.activeSavedFilter = "";
        clearTimeout(this.searchTimer);
        this.searchTimer = setTimeout(() => this.refresh(), 250);
    }

    async setFilter(key, value) {
        this.state.activeSavedFilter = "";
        const filter = this.config.filters.find((item) => item.key === key);
        if (filter?.multiple) {
            const selected = this.state.filters[key] || [];
            this.state.filters[key] = selected.includes(value)
                ? selected.filter((item) => item !== value)
                : [...selected, value];
        } else {
            this.state.filters[key] = this.state.filters[key] === value ? null : value;
        }
        await this.refresh();
    }

    async setQuickFilter(key, value) {
        this.state.activeSavedFilter = "";
        const selected = this.state.filters[key] || [];
        this.state.filters[key] = selected.length === 1 && selected[0] === value
            ? []
            : [value];
        await this.refresh();
    }

    isQuickFilterSelected(key, value) {
        const selected = this.state.filters[key];
        return Array.isArray(selected)
            ? selected.length === 1 && selected[0] === value
            : selected === value;
    }

    isFilterSelected(key, value) {
        const selected = this.state.filters[key];
        return Array.isArray(selected) ? selected.includes(value) : selected === value;
    }

    getFilterCount(filter, option) {
        return this.state.filterCounts[`${filter.key}:${option.value}`] ?? 0;
    }

    toggleVisibleRecords(event) {
        const visibleIds = this.state.records.map((record) => record.id);
        this.state.selectedIds = event.target.checked
            ? [...new Set([...this.state.selectedIds, ...visibleIds])]
            : this.state.selectedIds.filter((id) => !visibleIds.includes(id));
    }

    toggleRecordSelection(id) {
        this.state.selectedIds = this.state.selectedIds.includes(id)
            ? this.state.selectedIds.filter((selectedId) => selectedId !== id)
            : [...this.state.selectedIds, id];
    }

    get allVisibleRecordsSelected() {
        return this.state.records.length > 0
            && this.state.records.every((record) => this.state.selectedIds.includes(record.id));
    }

    get hasSelectedRecords() {
        return this.state.selectedIds.length > 0;
    }

    exportCustomers() {
        const records = this.hasSelectedRecords
            ? this.state.records.filter((record) => this.state.selectedIds.includes(record.id))
            : this.state.records;
        const columns = [
            ["Mã khách hàng", "customer_id"],
            ["Họ tên khách hàng", "customer_name"],
            ["Email", "email"],
            ["Số điện thoại", "phone"],
            ["Địa chỉ", "address"],
            ["Loại khách", "customer_type"],
            ["Mức thu nhập", "income_level"],
            ["Tên công ty", "company_name"],
            ["Trạng thái", "customer_status"],
        ];
        const escapeCsv = (value) => {
            const text = String(value ?? "");
            const safeText = /^[=+@-]/.test(text) || text.charCodeAt(0) === 9 || text.charCodeAt(0) === 13
                ? `'${text}`
                : text;
            return `"${safeText.replaceAll('"', '""')}"`;
        };
        const rows = records.map((record) =>
            columns.map(([, field]) => {
                const value = ["customer_type", "income_level", "customer_status"].includes(field)
                    ? this.labelFor(field, record[field])
                    : record[field];
                return escapeCsv(value);
            })
        );
        const csv = [columns.map(([label]) => escapeCsv(label)), ...rows]
            .map((row) => row.join(","))
            .join("\r\n");
        downloadFile(`\uFEFF${csv}`, "danh-sach-khach-hang.csv", "text/csv;charset=utf-8");
    }

    exportCurrentRecords() {
        if (this.config.layout === "customer") {
            this.exportCustomers();
            return;
        }
        const columns = EXPORT_COLUMNS[this.config.layout] || [];
        const escapeCsv = (value) => {
            const text = String(value ?? "");
            const safeText = /^[=+@-]/.test(text) || text.charCodeAt(0) === 9 || text.charCodeAt(0) === 13
                ? `'${text}`
                : text;
            return `"${safeText.replaceAll('"', '""')}"`;
        };
        const valueFor = (record, field) => {
            const value = record[field];
            if (Array.isArray(value)) {
                if (value.length === 2 && typeof value[0] === "number") {
                    return value[1];
                }
                return value.map((id) => this.tagNames[id] || id).join(", ");
            }
            if (typeof value === "boolean") {
                return value ? "Có" : "Không";
            }
            if (["state", "category", "priority", "campaign_type", "channel", "target_segment"].includes(field)) {
                return this.labelFor(field, value);
            }
            return value;
        };
        const rows = [
            columns.map(([label]) => escapeCsv(label)),
            ...this.state.records.map((record) =>
                columns.map(([, field]) => escapeCsv(valueFor(record, field)))
            ),
        ];
        const csv = rows.map((row) => row.join(",")).join(String.fromCharCode(13, 10));
        const filename = `qlkh-${this.model.replaceAll("_", "-")}.csv`;
        downloadFile(`${String.fromCharCode(0xfeff)}${csv}`, filename, "text/csv;charset=utf-8");
    }

    getFilterOptions(filter) {
        return this.state.filterOptions[filter.key] || filter.options || [];
    }

    filterIcon(filter) {
        return FILTER_ICONS[filter.key] || "filter_alt";
    }

    columnIcon(value) {
        return COLUMN_ICONS[value] || "circle";
    }

    categoryIcon(value) {
        return {
            general: "sticky_note_2",
            care: "favorite",
            commercial: "work",
            billing: "credit_card",
            risk: "warning",
            complaint: "report",
            suggestion: "lightbulb",
            service: "support_agent",
            compliment: "thumb_up",
        }[value] || "sell";
    }

    async openRecord(id) {
        await this.action.doAction({
            type: "ir.actions.act_window",
            name: this.config.title,
            res_model: this.model,
            res_id: id,
            views: [[false, "form"]],
            target: "current",
        });
    }

    async createRecord() {
        await this.action.doAction({
            type: "ir.actions.act_window",
            name: `Tạo ${this.config.title.toLowerCase()}`,
            res_model: this.model,
            views: [[false, "form"]],
            target: "current",
        });
    }

    recordsForState(state) {
        return this.state.records.filter((record) => record.state === state);
    }

    async toggleNoteField(record, field) {
        await this.orm.write("note", [record.id], { [field]: !record[field] });
        await this.refresh();
    }

    async archiveNote(record) {
        await this.orm.write("note", [record.id], { active: false });
        await this.refresh();
    }

    async loadMore() {
        if (!this.state.loading && this.state.offset < this.state.total) {
            await this.refresh(true);
        }
    }

    labelFor(field, value) {
        return SELECTION_LABELS[field]?.[value] || value || "—";
    }

    relationName(value) {
        return Array.isArray(value) ? value[1] : "";
    }

    tagName(id) {
        return this.state.tagNames[id] || "";
    }

    initials(value) {
        return (value || "?")
            .trim()
            .split(/\s+/)
            .slice(-2)
            .map((part) => part[0])
            .join("")
            .toUpperCase();
    }

    formatNumber(value, decimals = 0) {
        return new Intl.NumberFormat("vi-VN", {
            maximumFractionDigits: decimals,
            minimumFractionDigits: decimals,
        }).format(Number(value) || 0);
    }

    formatMetric(value, format) {
        if (format === "currency") {
            return this.formatCurrency(value, "VND");
        }
        if (format === "rating") {
            return `${this.formatNumber(value, 1)} / 5`;
        }
        if (format === "hours") {
            return `${this.formatNumber(value, 1)} giờ`;
        }
        return this.formatNumber(value);
    }

    formatCurrency(value, currency = "VND") {
        if (/^[A-Z]{3}$/.test(currency)) {
            return new Intl.NumberFormat("vi-VN", {
                style: "currency",
                currency,
                maximumFractionDigits: 0,
            }).format(Number(value) || 0);
        }
        return `${this.formatNumber(value)} ${currency || ""}`.trim();
    }

    formatRecordCurrency(record, field) {
        const currency = this.relationName(record.currency_id) || "VND";
        return this.formatCurrency(record[field], currency);
    }

    progressWidth(value) {
        return `${Math.min(Math.max(Number(value) || 0, 0), 100)}%`;
    }

    formatDate(value) {
        if (!value) {
            return "Chưa cập nhật";
        }
        const [year, month, day] = String(value).slice(0, 10).split("-");
        return year && month && day ? `${day}/${month}/${year}` : String(value);
    }

    stateClass(value) {
        return `is-${value || "unknown"}`;
    }

    priorityClass(value) {
        return `priority-${value || "normal"}`;
    }

    isStarFilled(rating, star) {
        return Number(rating) >= star;
    }

    customerAvatarUrl(record) {
        const version = record.write_date ? encodeURIComponent(record.write_date) : "1";
        return `/web/image/customer/${record.id}/image?unique=${version}`;
    }

    onAvatarError(ev, name) {
        const img = ev.currentTarget;
        const fallback = document.createElement("span");
        fallback.className = "o_qlkh_avatar";
        fallback.textContent = this.initials(name);
        img.replaceWith(fallback);
    }

    get hasMore() {
        return this.state.offset < this.state.total;
    }
}

registry.category("actions").add("qlkh.workspace", QlkhWorkspace);
