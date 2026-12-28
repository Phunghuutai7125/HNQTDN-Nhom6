import { Component, proxy, t, useProps } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class DnuRatingField extends Component {
    static template = "quan_ly_khach_hang.DnuRatingField";
    props = useProps({
        ...standardFieldProps,
        readonly: t.boolean().optional(),
    });

    setup() {
        this.state = proxy({ hoverIndex: -1 });
    }

    get options() {
        return Array.from(this.props.record.fields[this.props.name].selection);
    }

    get selectedIndex() {
        return this.options.findIndex(
            ([value]) => value === this.props.record.data[this.props.name]
        );
    }

    get ariaLabel() {
        return this.options[this.selectedIndex]?.[1] || "Chưa đánh giá";
    }

    get stars() {
        return this.options.map(([value, label], index) => ({
            value,
            label,
            filled: index <= (this.state.hoverIndex >= 0 ? this.state.hoverIndex : this.selectedIndex),
        }));
    }

    async setRating(value) {
        await this.props.record.update({ [this.props.name]: value });
    }
}

registry.category("fields").add("dnu_rating", {
    component: DnuRatingField,
    displayName: "Đánh giá sao",
    supportedTypes: ["selection"],
    extractProps({ viewType }, dynamicInfo) {
        return {
            readonly: dynamicInfo.readonly || viewType === "list",
        };
    },
});
