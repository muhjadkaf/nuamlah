import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { user } from "@web/core/user";

const MODEL = "x_namlah.koloni.dashboard";

/**
 * Dashboard Koloni Saya — client action fullscreen untuk Ratu/Admin koloni.
 * Scope dihitung server-side (company_ids user); JS tidak mengirim filter koloni.
 */
export class KoloniRatuDashboard extends Component {
    static template = "namlah_catalog.KoloniRatuDashboard";
    static target = "fullscreen";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        const now = new Date();
        const hour = now.getHours();
        this.state = proxy({
            greeting: hour < 11 ? "Selamat pagi" : hour < 15 ? "Selamat siang" : hour < 18 ? "Selamat sore" : "Selamat malam",
            userName: user.name || "Ratu",
            koloniName: "",
            loading: true,
            error: false,
            busy: {},
            kpi: { pending: 0, published: 0, rejected: 0, forSale: 0, kurasiAktif: 0, aliansiAktif: 0, megaPick: 0 },
            pendingItems: [],
            publishedItems: [],
        });
        onWillStart(() => this.load());
    }

    async load() {
        try {
            const data = await this.orm.call(MODEL, "get_data", []);
            this.state.kpi = data.kpi;
            this.state.pendingItems = data.pendingItems;
            this.state.publishedItems = data.publishedItems;
            this.state.koloniName = data.koloniName;
            this.state.loading = false;
            this.state.error = false;
        } catch (e) {
            console.error("Dashboard Koloni Saya:", e);
            this.state.error = true;
            this.state.loading = false;
        }
    }

    async reload() {
        this.state.loading = true;
        await this.load();
    }

    setBusy(id, on) {
        this.state.busy[id] = on || undefined;
        if (!on) {
            delete this.state.busy[id];
        }
    }

    async publish(item) {
        if (this.state.busy[item.id]) return;
        this.setBusy(item.id, true);
        try {
            await this.orm.call(MODEL, "action_publish", [item.id]);
            this.notification.add(`"${item.name}" diterbitkan.`, { type: "success" });
            await this.load();
        } catch (e) {
            this.notification.add(this.errorMessage(e), { type: "danger" });
        } finally {
            this.setBusy(item.id, false);
        }
    }

    async reject(item) {
        if (this.state.busy[item.id]) return;
        const reason = window.prompt("Alasan penolakan:", "");
        if (reason === null) return;
        this.setBusy(item.id, true);
        try {
            await this.orm.call(MODEL, "action_reject", [item.id, reason]);
            this.notification.add(`"${item.name}" ditolak.`, { type: "warning" });
            await this.load();
        } catch (e) {
            this.notification.add(this.errorMessage(e), { type: "danger" });
        } finally {
            this.setBusy(item.id, false);
        }
    }

    async toggleSell(item) {
        if (this.state.busy[item.id]) return;
        this.setBusy(item.id, true);
        try {
            const result = await this.orm.call(MODEL, "toggle_sell", [item.id]);
            this.notification.add(
                result.sellOnLokalmart
                    ? `"${item.name}" dijual di LokalMart.`
                    : `"${item.name}" dimatikan dari LokalMart.`,
                { type: "success" }
            );
            await this.load();
        } catch (e) {
            this.notification.add(this.errorMessage(e), { type: "danger" });
        } finally {
            this.setBusy(item.id, false);
        }
    }

    editSubmission(id) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Submission Produk",
            res_model: "x_namlah.product.submission",
            res_id: id,
            view_mode: "form",
        });
    }

    errorMessage(e) {
        return (e && e.message && e.message.data && e.message.data.message) || e.message || "Aksi gagal.";
    }

    formatRupiah(value) {
        const n = Number(value) || 0;
        return "Rp " + Math.round(n).toLocaleString("id-ID");
    }

    formatDate(value) {
        if (!value) return "-";
        const d = new Date(value);
        return d.toLocaleDateString("id-ID", { day: "2-digit", month: "short", year: "numeric" });
    }
}

registry.category("actions").add("namlah_catalog.koloni_ratu_dashboard", KoloniRatuDashboard);
