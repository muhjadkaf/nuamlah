import { Component, onMounted, onWillDestroy, onWillStart, proxy, signal } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { user } from "@web/core/user";

/**
 * Home View Namlah — penggabungan Beranda Namlah (hero + KPI) dengan
 * Home View ala Enterprise: grid semua aplikasi + pencarian + hotkey.
 */
export class NamlahDashboard extends Component {
    static template = "namlah_theme.NamlahDashboard";
    // Membuka dashboard fullscreen seperti beranda, tanpa navbar backend.
    static target = "fullscreen";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.menu = useService("menu");
        const now = new Date();
        const hour = now.getHours();
        const greeting =
            hour < 11 ? "Selamat pagi" :
            hour < 15 ? "Selamat siang" :
            hour < 18 ? "Selamat sore" : "Selamat malam";
        this.state = proxy({
            greeting,
            userName: "",
            roleCode: "",
            koloniCode: "",
            semutId: "",
            kpi: {
                membership: 0,
                validation: 0,
                orders: 0,
                orderTotal: 0,
                tasks: 0,
            },
            error: false,
            appQuery: "",
            release: { version: "", updatedAt: "" },
        });
        this.searchInput = signal.ref();
        this._onGlobalKeydown = this._onGlobalKeydown.bind(this);

        onWillStart(async () => {
            // Stempel versi rilis — diambil dari server agar berubah tiap deploy.
            try {
                const res = await fetch("/api/namlah/version", {
                    headers: { Accept: "application/json" },
                });
                if (res.ok) {
                    const info = await res.json();
                    this.state.release.version = info.version || "";
                    this.state.release.updatedAt = info.updatedAt || "";
                }
            } catch (e) {
                // Footer tetap tampil tanpa versi bila endpoint belum tersedia.
            }
            try {
                const uid = user.userId;
                const users = await this.orm.read("res.users", [uid], [
                    "name",
                    "x_namlah_semut_id",
                    "x_namlah_role_code",
                    "x_namlah_koloni_code",
                ]);
                const me = users[0] || {};
                this.state.userName = me.name || "Semut";
                this.state.roleCode = me.x_namlah_role_code || "";
                this.state.koloniCode = me.x_namlah_koloni_code || "";
                this.state.semutId = me.x_namlah_semut_id || "";

                const start = new Date(); start.setHours(0, 0, 0, 0);
                const end = new Date(start); end.setDate(end.getDate() + 1);
                const dateStr = (d) => d.toISOString().slice(0, 19).replace("T", " ");
                const [membership, validation, ordersToday, myTasks] = await Promise.all([
                    this.orm.searchCount("x_namlah.membership", []).catch(() => 0),
                    this.orm.searchCount("x_namlah.product.submission", [["x_status", "=", "pending"]]).catch(() => 0),
                    this.orm.searchRead("sale.order", [
                        ["date_order", ">=", dateStr(start)],
                        ["date_order", "<", dateStr(end)],
                    ], ["amount_total"]).catch(() => []),
                    this.orm.searchCount("project.task", [
                        ["user_ids", "in", [uid]],
                        ["stage_id.fold", "=", false],
                    ]).catch(() => 0),
                ]);
                this.state.kpi.membership = membership;
                this.state.kpi.validation = validation;
                this.state.kpi.orders = ordersToday.length;
                this.state.kpi.orderTotal = ordersToday.reduce((sum, o) => sum + (o.amount_total || 0), 0);
                this.state.kpi.tasks = myTasks;
            } catch (e) {
                this.state.error = true;
            }
        });

        onMounted(() => {
            window.addEventListener("keydown", this._onGlobalKeydown);
            const input = this.searchInput();
            if (input) {
                input.focus();
            }
        });

        onWillDestroy(() => {
            window.removeEventListener("keydown", this._onGlobalKeydown);
        });
    }

    apps() {
        const query = (this.state.appQuery || "").trim().toLowerCase();
        const apps = this.menu.getApps() || [];
        if (!query) {
            return apps;
        }
        return apps.filter((app) => (app.name || "").toLowerCase().includes(query));
    }

    onSearchInput(ev) {
        this.state.appQuery = ev.target.value;
    }

    onSearchKeydown(ev) {
        if (ev.key === "Enter") {
            const apps = this.apps();
            if (apps.length === 1) {
                this.openApp(apps[0]);
            } else if (apps.length > 1) {
                this.openApp(apps[0]);
            }
        } else if (ev.key === "Escape") {
            this.state.appQuery = "";
        }
    }

    _onGlobalKeydown(ev) {
        const tag = ev.target && ev.target.tagName;
        const editable = ev.target && ev.target.isContentEditable;
        if (editable || ["INPUT", "TEXTAREA", "SELECT"].includes(tag)) {
            return;
        }
        if (ev.key === "/") {
            ev.preventDefault();
            const input = this.searchInput();
            if (input) {
                input.focus();
            }
        } else if (ev.key === "Escape" && this.state.appQuery) {
            this.state.appQuery = "";
        } else if (/^[1-9]$/.test(ev.key)) {
            const index = Number(ev.key) - 1;
            const apps = this.apps();
            if (index < apps.length) {
                this.openApp(apps[index]);
            }
        }
    }

    async openApp(app) {
        try {
            await this.menu.selectMenu(app);
        } catch (e) {
            console.warn("Namlah Home View: gagal membuka aplikasi", app && app.xmlid, e);
        }
    }

    formatRupiah(value) {
        const n = Number(value) || 0;
        if (n >= 1000000000) return "Rp " + (n / 1000000000).toFixed(1).replace(".", ",") + " M";
        if (n >= 1000000) return "Rp " + (n / 1000000).toFixed(1).replace(".", ",") + " jt";
        return "Rp " + Math.round(n).toLocaleString("id-ID");
    }

    async openAction(xmlId) {
        try {
            await this.action.doAction(xmlId);
        } catch (e) {
            // Modul yang menyediakan action belum terpasang — abaikan dengan tenang.
            console.warn("Namlah Home View: gagal membuka", xmlId, e);
        }
    }

    shortcuts() {
        return [
            { label: "Kurasi Katalog", icon: "fa-check-circle", action: "namlah_catalog.action_kurasi_katalog_tasks", hint: "Validasi produk dari ratu" },
            { label: "Validasi Produk", icon: "fa-inbox", action: "namlah_core.x_namlah_product_submission_action", hint: "Antrean submission" },
            { label: "Misi Namlah", icon: "fa-flag-checkered", action: "namlah_project.action_namlah_missions", hint: "Pekerjaan & target" },
            { label: "Pesanan", icon: "fa-shopping-cart", action: "sale.action_orders", hint: "Penjualan hari ini" },
            { label: "Membership", icon: "fa-users", action: "namlah_core.x_namlah_membership_action", hint: "Semut terdaftar" },
            { label: "Jejaring Koloni", icon: "fa-link", action: "namlah_core.x_namlah_koloni_link_action", hint: "Aliansi & kerja sama" },
            { label: "WhatsApp Log", icon: "fa-whatsapp", action: "namlah_whatsapp.x_namlah_whatsapp_message_action", hint: "Notifikasi terkirim" },
            { label: "Partner", icon: "fa-building", action: "base.action_partner_form", hint: "Master data kontak" },
        ];
    }
}

registry.category("actions").add("namlah_theme.dashboard", NamlahDashboard);
