import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { user } from "@web/core/user";

/**
 * Dashboard Produk Koloni — pusat kendali Institute/Admin untuk seluruh
 * katalog koloni: antrean validasi, produk terbit per koloni, aliansi,
 * dan kurasi Mega. Fullscreen client action (seperti Beranda Namlah).
 */
export class KoloniProductDashboard extends Component {
    static template = "namlah_catalog.KoloniProductDashboard";
    static target = "fullscreen";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        const now = new Date();
        const hour = now.getHours();
        const greeting =
            hour < 11 ? "Selamat pagi" :
            hour < 15 ? "Selamat siang" :
            hour < 18 ? "Selamat sore" : "Selamat malam";
        this.state = proxy({
            greeting,
            userName: user.name || "Institute",
            loading: true,
            error: false,
            kpi: {
                pending: 0,
                published: 0,
                rejected: 0,
                forSale: 0,
                kurasiAktif: 0,
                aliansiAktif: 0,
                megaPick: 0,
            },
            rows: [],
            pendingItems: [],
        });

        onWillStart(() => this.load());
    }

    async load() {
        const orm = this.orm;
        try {
            const [pending, published, rejected, forSale, kurasiAktif, aliansiAktif, megaPick] =
                await Promise.all([
                    orm.searchCount("x_namlah.product.submission", [["x_status", "=", "pending"]]),
                    orm.searchCount("x_namlah.product.submission", [["x_status", "=", "published"]]),
                    orm.searchCount("x_namlah.product.submission", [["x_status", "=", "rejected"]]),
                    orm.searchCount("x_namlah.product.submission", [
                        ["x_status", "=", "published"],
                        ["x_sell_on_lokalmart", "=", true],
                    ]),
                    orm.searchCount("project.task", [
                        ["project_id.x_namlah_is_kurasi", "=", true],
                        ["stage_id.fold", "=", false],
                    ]).catch(() => 0),
                    orm.searchCount("x_namlah.koloni.link", [["x_status", "=", "approved"]]),
                    orm.searchCount("x_namlah.mega.catalog.pick", [["x_active", "=", true]]),
                ]);
            this.state.kpi = { pending, published, rejected, forSale, kurasiAktif, aliansiAktif, megaPick };

            // Koloni diketahui dari partner koloni + kode di submission
            const [koloniPartners, subCodes] = await Promise.all([
                orm.searchRead("res.partner", [["x_namlah_is_koloni", "=", true]], ["name", "x_namlah_koloni_code"]),
                orm.searchRead("x_namlah.product.submission", [], ["x_koloni_code"]),
            ]);
            const nameByCode = new Map(koloniPartners.map((p) => [p.x_namlah_koloni_code, p.name]));
            const codes = new Set([
                ...koloniPartners.map((p) => p.x_namlah_koloni_code).filter(Boolean),
                ...subCodes.map((s) => s.x_koloni_code).filter(Boolean),
            ]);
            const rows = [];
            for (const code of [...codes].sort()) {
                const [pend, pub, rej, sell] = await Promise.all([
                    orm.searchCount("x_namlah.product.submission", [["x_koloni_code", "=", code], ["x_status", "=", "pending"]]),
                    orm.searchCount("x_namlah.product.submission", [["x_koloni_code", "=", code], ["x_status", "=", "published"]]),
                    orm.searchCount("x_namlah.product.submission", [["x_koloni_code", "=", code], ["x_status", "=", "rejected"]]),
                    orm.searchCount("x_namlah.product.submission", [
                        ["x_koloni_code", "=", code],
                        ["x_status", "=", "published"],
                        ["x_sell_on_lokalmart", "=", true],
                    ]),
                ]);
                rows.push({
                    code,
                    name: nameByCode.get(code) || code,
                    pending: pend,
                    published: pub,
                    rejected: rej,
                    forSale: sell,
                });
            }
            rows.sort((a, b) => b.pending - a.pending || b.published - a.published || a.code.localeCompare(b.code));
            this.state.rows = rows;

            this.state.pendingItems = await orm.searchRead(
                "x_namlah.product.submission",
                [["x_status", "=", "pending"]],
                ["x_name", "x_koloni_code", "x_price", "x_kind", "x_submitted_by_partner_id", "create_date"],
                { limit: 8, order: "create_date asc" }
            );
            this.state.loading = false;
        } catch (e) {
            console.error("Dashboard Produk Koloni:", e);
            this.state.error = true;
            this.state.loading = false;
        }
    }

    async reload() {
        this.state.loading = true;
        this.state.error = false;
        await this.load();
    }

    get totalKoloni() {
        return this.state.rows.length;
    }

    formatRupiah(value) {
        const n = Number(value) || 0;
        if (n >= 1000000000) return "Rp " + (n / 1000000000).toFixed(1).replace(".", ",") + " M";
        if (n >= 1000000) return "Rp " + (n / 1000000).toFixed(1).replace(".", ",") + " jt";
        return "Rp " + Math.round(n).toLocaleString("id-ID");
    }

    formatDate(value) {
        if (!value) return "-";
        const d = new Date(value);
        return d.toLocaleDateString("id-ID", { day: "2-digit", month: "short", year: "numeric" });
    }

    m2oName(value) {
        return Array.isArray(value) ? value[1] : value || "-";
    }

    openSubmission(id) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Submission Produk",
            res_model: "x_namlah.product.submission",
            res_id: id,
            view_mode: "form",
        });
    }

    openKoloniKurasi(code) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Kurasi Katalog — " + code,
            res_model: "project.task",
            view_mode: "kanban,list",
            domain: [["project_id.x_namlah_is_kurasi", "=", true], ["x_namlah_koloni_code", "=", code]],
        });
    }

    async openAction(xmlId) {
        try {
            await this.action.doAction(xmlId);
        } catch (e) {
            console.warn("Dashboard Produk Koloni: gagal membuka", xmlId, e);
        }
    }

    shortcuts() {
        return [
            { label: "Submission Produk", icon: "fa-inbox", action: "namlah_core.x_namlah_product_submission_action", hint: "Antrean validasi usulan" },
            { label: "Kurasi Katalog", icon: "fa-check-circle", action: "namlah_catalog.action_kurasi_katalog_tasks", hint: "Semua task kurasi lintas koloni" },
            { label: "Kurasi Mega", icon: "fa-star", action: "namlah_core.x_namlah_mega_catalog_pick_action", hint: "Pilihan Mega/Mitramart" },
            { label: "Foto Produk", icon: "fa-image", action: "namlah_core.x_namlah_product_image_action", hint: "Moderasi foto QC" },
            { label: "Ulasan Produk", icon: "fa-star-half-o", action: "namlah_core.x_namlah_product_review_action", hint: "Rating & ulasan" },
            { label: "Koloni Link", icon: "fa-link", action: "namlah_core.x_namlah_koloni_link_action", hint: "Aliansi & kerja sama" },
            { label: "Membership", icon: "fa-users", action: "namlah_core.x_namlah_membership_action", hint: "Semut terdaftar" },
            { label: "Katalog Publik", icon: "fa-globe", action: null, href: "/katalog", hint: "Etalase publik Lokalmart" },
        ];
    }
}

registry.category("actions").add("namlah_catalog.koloni_product_dashboard", KoloniProductDashboard);
