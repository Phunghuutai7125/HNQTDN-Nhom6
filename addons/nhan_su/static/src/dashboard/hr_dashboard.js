/** @odoo-module **/

import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const MODEL_NAMES = {
    nhan_vien: "Nhân viên",
    don_vi: "Đơn vị",
    chuc_vu: "Chức vụ",
    chung_chi_bang_cap: "Chứng chỉ, bằng cấp",
    danh_sach_chung_chi_bang_cap: "Hồ sơ chứng chỉ, bằng cấp",
    lich_su_cong_tac: "Lịch sử công tác",
};

export class NhanSuCategoryDashboard extends Component {
    static template = "nhan_su.CategoryDashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = proxy({ loading: true, data: null });

        onWillStart(async () => {
            this.state.data = await this.loadDashboardData();
            this.state.loading = false;
        });
    }

    async loadDashboardData() {
        const [
            employeeCount,
            activeEmployeeCount,
            unitCount,
            positionCount,
            certificateTypeCount,
            historyCount,
            certificateAssignmentCount,
            units,
            positions,
            certificates,
        ] = await Promise.all([
            this.orm.searchCount("nhan_vien", []),
            this.orm.searchCount("nhan_vien", [["employment_status", "=", "active"]]),
            this.orm.searchCount("don_vi", []),
            this.orm.searchCount("chuc_vu", []),
            this.orm.searchCount("chung_chi_bang_cap", []),
            this.orm.searchCount("lich_su_cong_tac", []),
            this.orm.searchCount("danh_sach_chung_chi_bang_cap", []),
            this.orm.searchRead("don_vi", [], ["ma_don_vi", "ten_don_vi"], {
                limit: 100,
                order: "ten_don_vi",
            }),
            this.orm.searchRead("chuc_vu", [], ["ma_chuc_vu", "ten_chuc_vu"], {
                limit: 6,
                order: "ten_chuc_vu",
            }),
            this.orm.searchRead(
                "chung_chi_bang_cap",
                [],
                ["ma_chung_chi_bang_cap", "ten_chung_chi_bang_cap"],
                { limit: 6, order: "ten_chung_chi_bang_cap" }
            ),
        ]);
        const [unitDetails, positionCounts, certificateCounts] = await Promise.all([
            this.orm.searchRead(
                "don_vi",
                [["id", "in", units.map((unit) => unit.id)]],
                [
                    "manager_id",
                    "email",
                    "extension",
                    "capacity",
                    "focus_areas",
                    "active",
                    "employee_count",
                ],
                { limit: 100, order: "ten_don_vi" }
            ),
            Promise.all(
                positions.map((position) =>
                    this.orm.searchCount("nhan_vien", [
                        ["current_chuc_vu_id", "=", position.id],
                    ])
                )
            ),
            Promise.all(
                certificates.map((certificate) =>
                    this.orm.searchCount("danh_sach_chung_chi_bang_cap", [
                        ["chung_chi_bang_cap_id", "=", certificate.id],
                    ])
                )
            ),
        ]);
        const unitDetailsById = new Map(unitDetails.map((unit) => [unit.id, unit]));

        return {
            employees: { total: employeeCount, active: activeEmployeeCount },
            unitCount,
            positionCount,
            certificateTypeCount,
            historyCount,
            certificateAssignmentCount,
            units: units.map((unit) => {
                const details = unitDetailsById.get(unit.id) || {};
                const employeeCount = details.employee_count || 0;
                const capacity = details.capacity || 0;
                return {
                    ...unit,
                    ...details,
                    utilizationPercent: capacity
                        ? Math.min(Math.round((employeeCount / capacity) * 100), 100)
                        : 0,
                };
            }),
            positions: positions.map((position, index) => ({
                ...position,
                employeeCount: positionCounts[index],
            })),
            certificates: certificates.map((certificate, index) => ({
                ...certificate,
                assignedCount: certificateCounts[index],
            })),
        };
    }

    countLabel(count) {
        return new Intl.NumberFormat("vi-VN").format(count);
    }

    async openModel(model, domain = []) {
        await this.action.doAction({
            type: "ir.actions.act_window",
            name: MODEL_NAMES[model],
            res_model: model,
            views: [[false, "list"], [false, "form"]],
            domain,
        });
    }
}

registry.category("actions").add(
    "nhan_su.category_dashboard",
    NhanSuCategoryDashboard
);
