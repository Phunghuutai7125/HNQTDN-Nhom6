import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { useChart } from "@web/core/utils/chart_hook";

const CHART_COLORS = {
    teal: "#0d9488",
    tealLight: "rgba(13, 148, 136, 0.12)",
    blue: "#2563eb",
    green: "#059669",
    orange: "#d97706",
    red: "#e11d48",
    purple: "#7c3aed",
    muted: "#cbd5e1",
};

export class QlkdManagementDashboard extends Component {
    static template = "quan_ly_kinh_doanh.ManagementDashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = proxy({ loading: true, data: null, period: "12m" });
        this.revenueChart = useChart(() => this.buildMonthlyChart("revenue", true));
        this.customersChart = useChart(() => this.buildMonthlyChart("customers"));
        this.contractsChart = useChart(() => this.buildMonthlyChart("contracts"));
        this.employeeChart = useChart(() =>
            this.buildDoughnutChart("employee_status", [
                CHART_COLORS.teal,
                CHART_COLORS.orange,
                CHART_COLORS.red,
            ])
        );
        this.customerTypesChart = useChart(() =>
            this.buildDoughnutChart("customer_types", [
                CHART_COLORS.teal,
                CHART_COLORS.blue,
            ])
        );
        this.contractStatusChart = useChart(() =>
            this.buildDoughnutChart("contract_status", [
                CHART_COLORS.orange,
                CHART_COLORS.green,
                CHART_COLORS.red,
            ])
        );
        this.pipelineChart = useChart(() =>
            this.buildHorizontalChart(
                this.state.data?.opportunities.pipeline || [],
                "revenue",
                true
            )
        );
        this.performersChart = useChart(() =>
            this.buildHorizontalChart(
                this.state.data?.sales.top_performers || [],
                "revenue",
                true
            )
        );
        this.feedbackChart = useChart(() =>
            this.buildRatingChart(this.state.data?.feedback_ratings || [])
        );

        onWillStart(async () => {
            this.state.data = await this.orm.call(
                "qlkd.dashboard",
                "get_dashboard_data",
                []
            );
            this.state.loading = false;
        });
    }

    get monthlyData() {
        const months = this.state.data?.monthly || [];
        if (this.state.period === "6m") {
            return months.slice(-6);
        }
        if (this.state.period === "year") {
            const year = String(this.state.data?.current_year);
            return months.filter((month) => month.key.startsWith(year));
        }
        return months;
    }

    get monthlyRangeLabel() {
        const months = this.monthlyData;
        if (!months.length) {
            return "";
        }
        const formatMonth = (month) =>
            `${month.label}/${month.key.slice(0, 4)}`;
        return `${formatMonth(months[0])} – ${formatMonth(months[months.length - 1])}`;
    }

    formatCurrency(value) {
        const currency = this.state.data?.currency || "₫";
        return `${new Intl.NumberFormat("vi-VN", {
            maximumFractionDigits: 0,
        }).format(value || 0)} ${currency}`;
    }

    formatChartCurrency(value) {
        const currency = this.state.data?.currency || "₫";
        const amount = new Intl.NumberFormat("vi-VN", {
            notation: "compact",
            maximumFractionDigits: 1,
        }).format(value || 0);
        return `${amount} ${currency}`;
    }

    setPeriod(period) {
        if (["6m", "12m", "year"].includes(period)) {
            this.state.period = period;
        }
    }

    hasValues(field) {
        return (this.state.data?.[field] || []).some((row) => row.value > 0);
    }

    buildMonthlyChart(field, isCurrency = false) {
        const points = this.monthlyData;
        const values = points.map((point) => point[field]);
        const bar = field !== "revenue";
        const dataset = {
            data: values,
            label: field,
            borderColor: CHART_COLORS.teal,
            backgroundColor: bar ? "rgba(14, 143, 138, 0.78)" : CHART_COLORS.tealLight,
            borderWidth: bar ? 0 : 3,
            borderRadius: bar ? 7 : 0,
            maxBarThickness: 34,
            fill: !bar,
            tension: 0.35,
            pointRadius: bar ? 0 : 3,
            pointHoverRadius: bar ? 0 : 5,
            pointBackgroundColor: CHART_COLORS.teal,
        };
        return {
            type: bar ? "bar" : "line",
            data: {
                labels: points.map((point) => point.label),
                datasets: [dataset],
            },
            options: this.cartesianOptions(isCurrency),
        };
    }

    buildDoughnutChart(field, colors) {
        const rows = this.state.data?.[field] || [];
        return {
            type: "doughnut",
            data: {
                labels: rows.map((row) => row.label),
                datasets: [
                    {
                        data: rows.map((row) => row.value),
                        backgroundColor: colors,
                        borderColor: "#ffffff",
                        borderWidth: 4,
                        hoverOffset: 5,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "68%",
                plugins: {
                    legend: {
                        position: "bottom",
                        labels: {
                            color: "#526879",
                            padding: 16,
                            usePointStyle: true,
                            pointStyle: "circle",
                            boxWidth: 8,
                        },
                    },
                    tooltip: {
                        backgroundColor: "#183c4b",
                        padding: 10,
                    },
                },
            },
        };
    }

    buildHorizontalChart(rows, valueField, isCurrency = false) {
        return {
            type: "bar",
            data: {
                labels: rows.map((row) => row.name),
                datasets: [
                    {
                        data: rows.map((row) => row[valueField]),
                        backgroundColor: [
                            CHART_COLORS.teal,
                            CHART_COLORS.blue,
                            CHART_COLORS.green,
                            CHART_COLORS.orange,
                            CHART_COLORS.purple,
                            CHART_COLORS.muted,
                        ],
                        borderRadius: 7,
                        maxBarThickness: 22,
                    },
                ],
            },
            options: {
                ...this.cartesianOptions(isCurrency, true),
                indexAxis: "y",
                scales: {
                    x: {
                        beginAtZero: true,
                        grid: { color: "#e9f0f1" },
                        ticks: {
                            color: "#718494",
                            callback: (value) =>
                                isCurrency ? this.formatChartCurrency(value) : value,
                        },
                        border: { display: false },
                    },
                    y: {
                        grid: { display: false },
                        ticks: { color: "#526879" },
                        border: { display: false },
                    },
                },
            },
        };
    }

    buildRatingChart(rows) {
        return {
            type: "bar",
            data: {
                labels: rows.map((row) => row.label),
                datasets: [
                    {
                        data: rows.map((row) => row.value),
                        backgroundColor: [
                            CHART_COLORS.red,
                            CHART_COLORS.orange,
                            "#e3b842",
                            "#63aaa1",
                            CHART_COLORS.green,
                        ],
                        borderRadius: 7,
                        maxBarThickness: 38,
                    },
                ],
            },
            options: this.cartesianOptions(),
        };
    }

    cartesianOptions(isCurrency = false, isHorizontal = false) {
        return {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { intersect: false, mode: "index" },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: "#183c4b",
                    padding: 10,
                    callbacks: {
                        label: (context) => {
                            const value = isHorizontal
                                ? context.parsed.x
                                : context.parsed.y;
                            return ` ${isCurrency ? this.formatCurrency(value) : value}`;
                        },
                    },
                },
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { color: "#718494", maxRotation: 0 },
                    border: { display: false },
                },
                y: {
                    beginAtZero: true,
                    grid: { color: "#e9f0f1" },
                    ticks: {
                        color: "#718494",
                        precision: 0,
                        callback: (value) =>
                            isCurrency ? this.formatChartCurrency(value) : value,
                    },
                    border: { display: false },
                },
            },
        };
    }

    async openModel(model, domain = []) {
        await this.action.doAction({
            type: "ir.actions.act_window",
            name: "Dữ liệu",
            res_model: model,
            views: [[false, "list"], [false, "form"]],
            domain,
        });
    }
}

registry.category("actions").add(
    "quan_ly_kinh_doanh.management_dashboard",
    QlkdManagementDashboard
);
