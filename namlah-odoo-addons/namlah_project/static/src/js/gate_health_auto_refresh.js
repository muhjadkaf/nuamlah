/** @odoo-module **/
import { registry } from "@web/core/registry";
import { Component, onMounted, onWillUnmount, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

class GateHealthAutoRefresh extends Component {
    static template = "namlah_project.GateHealthAutoRefresh";
    static props = ["*"];
    setup() {
        this.action = useService("action");
        this.state = useState({ last: new Date().toLocaleTimeString(), seconds: 30 });
        this._timer = null;
        onMounted(() => {
            this.open();
            this._timer = setInterval(() => this.open(), 30000);
        });
        onWillUnmount(() => { if (this._timer) clearInterval(this._timer); });
    }
    async open() {
        this.state.last = new Date().toLocaleTimeString();
        await this.action.doAction("namlah_project.action_gate_health_events", { clearBreadcrumbs: false });
    }
}

registry.category("actions").add("namlah_gate_health_auto_refresh", GateHealthAutoRefresh);
