/** @odoo-module **/
/**
 * Komunitas Namlah -- client action tabbed di dalam backend Odoo (Discuss).
 *
 * Tab: Kabar | Artikel | Forum | Pesan | Kelas
 *   Kabar   : feed pengumuman dari channel read-only + like & reply.
 *   Artikel : artikel internal (x_namlah.article); artikel yang di-post ke
 *             channel otomatis dibuat post teaser di channel (server-side).
 *   Channel : daftar channel Discuss + chat (like --, thread reply,
 *             buat channel komunitas baru, gabung/keluar channel).
 *   Pesan   : DM internal (channel_type='chat').
 *
 * Semua pengguna = internal user (base.group_user). Tidak mengubah core
 * Discuss; voice/video call & fitur penuh Discuss tetap di menu Discuss
 * bawaan (tombol "Buka Discuss" di header).
 */
import { Component, proxy, markup, onWillDestroy, onWillStart, signal, useEffect, useListener, useProps, useRef } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { user } from "@web/core/user";
import { rpc } from "@web/core/network/rpc";

// ---------------------------------------------------------------- helpers

function htmlToText(htmlStr) {
    if (!htmlStr) {
        return "";
    }
    return String(htmlStr)
        .replace(/<(script|style)[^>]*>[\s\S]*?<\/\1>/gi, " ")
        .replace(/<[^>]+>/g, " ")
        .replace(/&nbsp;/g, " ")
        .replace(/&amp;/g, "&")
        .replace(/&lt;/g, "<")
        .replace(/&gt;/g, ">")
        .replace(/&quot;/g, '"')
        .replace(/&#39;/g, "'")
        .replace(/\s+/g, " ")
        .trim();
}

function escapeHtml(s) {
    return String(s)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");
}

function textToHtml(text) {
    const raw = String(text || "").trim();
    if (!raw) {
        return "";
    }
    return raw
        .split(/\n{2,}/)
        .map((block) => `<p>${escapeHtml(block.trim()).replace(/\n/g, "<br/>")}</p>`)
        .join("");
}

const AVATAR_COLORS = ["#1F7A4D", "#B3372A", "#1D4E89", "#8A5A00", "#4A3A8C"];

function avatarColor(name) {
    let hash = 0;
    for (const unit of String(name || "?")) {
        hash = (hash * 31 + unit.charCodeAt(0)) & 0x7fffffff;
    }
    return AVATAR_COLORS[hash % AVATAR_COLORS.length];
}

function initialsOf(name) {
    const parts = String(name || "?").trim().split(/\s+/).filter(Boolean);
    if (!parts.length) {
        return "?";
    }
    if (parts.length === 1) {
        return parts[0].slice(0, 2).toUpperCase();
    }
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

function formatDateTime(iso) {
    if (!iso) {
        return "";
    }
    // Odoo mengembalikan naive UTC ("YYYY-MM-DD HH:MM:SS")
    const normalized = String(iso).replace(" ", "T") + "Z";
    const d = new Date(normalized);
    if (Number.isNaN(d.getTime())) {
        return String(iso);
    }
    return d.toLocaleString("id-ID", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
}

// ============================================================== component

export class NamlahLivekitTile extends Component {
    static template = "namlah_discuss.KomunitasLivekitTile";

    props = useProps({
        participant: Object,
    });

    setup() {
        this.videoRef = signal.ref();
        this.audioRef = signal.ref();
        useEffect(() => {
            const p = this.props.participant || {};
            const videoEl = this.videoRef();
            const audioEl = this.audioRef();
            if (videoEl) {
                if (p.videoTrack && typeof p.videoTrack.attach === "function") {
                    p.videoTrack.attach(videoEl);
                } else {
                    videoEl.srcObject = null;
                }
            }
            if (audioEl) {
                if (p.audioTrack && typeof p.audioTrack.attach === "function") {
                    p.audioTrack.attach(audioEl);
                } else {
                    audioEl.srcObject = null;
                }
            }
        });
    }

    get name() {
        return this.props.participant?.name || "Peserta";
    }

    initials() {
        return initialsOf(this.props.participant?.name || "P");
    }
}

export class NamlahKomunitas extends Component {
    static template = "namlah_discuss.Komunitas";
    static components = { NamlahLivekitTile };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.lkRoom = null;
        this.chatBodyRef = useRef("chatBody");
        this.chatFileRef = useRef("chatFile");
        this.state = proxy({
            tab: "kabar",
            currentPartnerId: user.partnerId || 0,
            myRoleCode: "",
            isAdmin: false,
            centralAccess: false,
            allowedKoloniCodes: null, // null = pusat/semua; array = scope koloni+aliansi
            // data
            channelList: [],       // channel (bukan DM)
            channelMembers: {},    // channelId -> { memberId, role, unread }
            dmChannels: [],        // channel_type='chat'
            categories: [],
            kabar: [],             // pesan pengumuman dari channel readonly
            kabarChannels: [],     // channel readonly (untuk composer)
            articles: [],
            kelasList: [],         // slide.channel (eLearning, published)
            kelasMembers: {},      // channelId -> { member_status, completion }
            kelasLoading: false,
            members: [],           // direktori anggota internal (res.users)
            membersLoading: false,
            memberQuery: "",
            memberKoloni: "",      // filter koloni/wilayah ("" = semua)
            dmChannelIds: [],      // id DM channel yang sudah ada
            channelQuery: "",      // filter channel forum
            // detail / panel
            selectedChannel: null,
            messages: [],
            messagesLoading: false,
            articleDetail: null,
            articleComments: [],
            threadOpen: false,
            threadParent: null,
            threadMessages: [],
            // ui
            loading: true,
            loadingList: false,
            articlesLoading: false,
            showArticleForm: false,
            articleForm: { title: "", channelId: "", body: "" },
            articleFormError: "",
            showChannelForm: false,
            channelForm: { name: "", description: "", categoryId: "" },
            channelFormError: "",
            lkCallOpen: false,
            lkKind: "voice",
            lkParticipants: [],
            lkLocalMicOn: true,
            lkLocalCameraOn: false,
            lkConnecting: false,
            lkRoomActive: false,
            lkRoomCount: 0,
            lkRoomParticipants: [],
            lkStatusPolling: false,
            chatComposer: "",
            replyComposer: "",
            kabarComposer: "",
            articleCommentComposer: "",
            pendingAttachments: [],
            uploadingAttachment: false,
            messageQuery: "",
            toast: "",
            error: "",
            polling: false,
        });
        this._toastTimer = null;
        this._pollTimer = null;

        onWillStart(async () => {
            try {
                this.state.isAdmin = await user.hasGroup("base.group_system");
            } catch (_e) {
                this.state.isAdmin = false;
            }
            try {
                const [me] = await this.orm.read("res.users", [user.userId], ["x_namlah_role_code"]);
                this.state.myRoleCode = (me && me.x_namlah_role_code) || "";
            } catch (_e) {
                this.state.myRoleCode = "";
            }
            await this._reloadAll();
            this.state.loading = false;
            this._pollTimer = window.setInterval(() => this._poll(), 8000);
        });

        onWillDestroy(() => {
            window.clearInterval(this._pollTimer);
            window.clearTimeout(this._toastTimer);
            if (this.lkRoom) {
                this.lkRoom.disconnect().catch(() => {});
                this.lkRoom = null;
            }
        });
    }

    // ---------------------------------------------------------- utilities

    avatarColor = avatarColor;
    initialsOf = initialsOf;
    formatDateTime = formatDateTime;
    markup = markup;

    _unreadSum(channels) {
        let total = 0;
        for (const ch of channels) {
            total += (ch.member && ch.member.unread) || 0;
        }
        return total;
    }

    get unreadChannelTotal() {
        return this._unreadSum(this.state.channelList);
    }

    get unreadDmTotal() {
        return this._unreadSum(this.state.dmChannels);
    }

    _showToast(message) {
        this.state.toast = message;
        window.clearTimeout(this._toastTimer);
        this._toastTimer = window.setTimeout(() => (this.state.toast = ""), 3500);
    }

    _fail(error, fallback) {
        this.state.error = fallback || String((error && error.message) || error);
    }

    async _loadScope() {
        try {
            const res = await rpc("/namlah/komunitas/scope", {});
            if (res && res.ok) {
                this.state.centralAccess = !!res.centralAccess;
                this.state.allowedKoloniCodes = Array.isArray(res.allowedKoloniCodes) ? res.allowedKoloniCodes : null;
            }
        } catch (_e) {
            // fallback: jangan buka scope; server tetap menegakkan
            this.state.centralAccess = false;
            this.state.allowedKoloniCodes = [];
        }
    }

    _koloniAllowed(code) {
        if (this.state.centralAccess || this.state.allowedKoloniCodes === null) {
            return true;
        }
        const normalized = (code || "").trim();
        if (!normalized) {
            return true;
        }
        return this.state.allowedKoloniCodes.includes(normalized);
    }

    async _reloadAll() {
        await this._loadScope();
        await Promise.all([this._loadCategories(), this._loadChannels(), this._loadArticles(), this._loadKelas(), this._loadMembers()]);
        await this._loadKabar();
    }

    async _poll() {
        if (this.state.polling) {
            return;
        }
        this.state.polling = true;
        try {
            const tasks = [];
            if (this.state.tab === "forum" || this.state.tab === "pesan") {
                tasks.push(this._loadChannels());
                if (this.state.selectedChannel) {
                    tasks.push(this._loadMessages(this.state.selectedChannel.id, true));
                }
            } else if (this.state.tab === "kabar") {
                tasks.push(this._loadKabar());
            }
            if (this.state.selectedChannel) {
                tasks.push(this._pollRoomStatus());
            }
            await Promise.all(tasks);
        } catch (_e) {
            // abaikan -- polling tidak boleh mengganggu UI
        } finally {
            this.state.polling = false;
        }
    }

    // ------------------------------------------------------ data loaders

    async _loadCategories() {
        try {
            const rows = await this.orm.searchRead("discuss.category", [], ["id", "name"], { order: "name asc" });
            this.state.categories = rows;
        } catch (_e) {
            this.state.categories = [];
        }
    }

    async _loadChannels() {
        this.state.loadingList = true;
        try {
            const memberRows = await this.orm.searchRead(
                "discuss.channel.member",
                [["partner_id", "=", this.state.currentPartnerId]],
                ["id", "channel_id", "channel_role", "message_unread_counter"]
            );
            const memberMap = {};
            const memberChannelIds = [];
            for (const row of memberRows) {
                const chId = row.channel_id && row.channel_id[0];
                if (!chId) {
                    continue;
                }
                memberMap[chId] = {
                    memberId: row.id,
                    role: row.channel_role || "",
                    unread: row.message_unread_counter || 0,
                };
                memberChannelIds.push(chId);
            }
            const [channels, chatChannels] = await Promise.all([
                this.orm.searchRead(
                    "discuss.channel",
                    [["channel_type", "=", "channel"], ["active", "=", true]],
                    ["id", "name", "description", "is_readonly", "member_count", "discuss_category_id", "channel_type", "x_namlah_koloni_code"],
                    { order: "name asc", limit: 200 }
                ),
                memberChannelIds.length
                    ? this.orm.searchRead(
                        "discuss.channel",
                        [["channel_type", "=", "chat"], ["id", "in", memberChannelIds]],
                        ["id", "name", "member_count", "channel_type", "x_namlah_koloni_code"]
                    )
                    : Promise.resolve([]),
            ]);
            // pesan terakhir per channel (chat + channel)
            const allIds = [...channels.map((c) => c.id), ...chatChannels.map((c) => c.id)];
            const lastRows = allIds.length
                ? await this.orm.searchRead(
                    "mail.message",
                    [["model", "=", "discuss.channel"], ["res_id", "in", allIds], ["message_type", "=", "comment"]],
                    ["id", "res_id", "body", "author_id", "date"],
                    { order: "id desc", limit: 300 }
                )
                : [];
            const lastByChannel = {};
            for (const row of lastRows) {
                if (!lastByChannel[row.res_id]) {
                    lastByChannel[row.res_id] = row;
                }
            }
            const decorate = (ch) => ({
                id: ch.id,
                name: ch.name,
                description: ch.description || "",
                isReadonly: !!ch.is_readonly,
                channelType: ch.channel_type || "channel",
                memberCount: ch.member_count || 0,
                categoryId: ch.discuss_category_id ? ch.discuss_category_id[0] : 0,
                categoryName: ch.discuss_category_id ? ch.discuss_category_id[1] : "Tanpa Kategori",
                koloniCode: ch.x_namlah_koloni_code || "",
                member: memberMap[ch.id] || null,
                unread: (memberMap[ch.id] && memberMap[ch.id].unread) || 0,
                lastMessage: lastByChannel[ch.id]
                    ? {
                        id: lastByChannel[ch.id].id,
                        bodyText: htmlToText(lastByChannel[ch.id].body).slice(0, 160),
                        author: (lastByChannel[ch.id].author_id && lastByChannel[ch.id].author_id[1]) || "",
                        date: lastByChannel[ch.id].date,
                    }
                    : null,
            });
            const visibleChannels = channels.filter((ch) => this._koloniAllowed(ch.x_namlah_koloni_code));
            const visibleChats = chatChannels.filter((ch) => this._koloniAllowed(ch.x_namlah_koloni_code));
            this.state.channelList = visibleChannels.map(decorate);
            this.state.channelMembers = memberMap;
            this.state.dmChannels = visibleChats
                .map(decorate)
                .sort((a, b) => ((b.lastMessage && b.lastMessage.id) || 0) - ((a.lastMessage && a.lastMessage.id) || 0));
        } catch (e) {
            this._fail(e, "Gagal memuat channel.");
        } finally {
            this.state.loadingList = false;
        }
    }

    _decorateMessages(rows) {
        const ids = rows.map((r) => r.id);
        const attachmentIds = Array.from(new Set(rows.flatMap((r) => r.attachment_ids || [])));
        const base = rows.map((row) => ({
            id: row.id,
            bodyText: htmlToText(row.body),
            bodyHtml: row.body || "",
            author: (row.author_id && row.author_id[1]) || "Sistem",
            authorId: (row.author_id && row.author_id[0]) || 0,
            isSelf: !!(row.author_id && row.author_id[0] === this.state.currentPartnerId),
            date: row.date,
            parentId: row.parent_id ? row.parent_id[0] : false,
            attachmentIds: row.attachment_ids || [],
            attachments: [],
            likeCount: 0,
            liked: false,
            replies: 0,
        }));
        if (!ids.length) {
            return Promise.resolve(base);
        }
        const attPromise = attachmentIds.length
            ? this.orm.searchRead("ir.attachment", [["id", "in", attachmentIds]], ["id", "name", "mimetype"])
            : Promise.resolve([]);
        return Promise.all([
            this.orm.searchRead(
                "mail.message.reaction",
                [["message_id", "in", ids], ["content", "=", "--"]],
                ["message_id", "partner_id"]
            ),
            this.orm.searchRead(
                "mail.message",
                [["parent_id", "in", ids], ["message_type", "=", "comment"]],
                ["id", "parent_id"]
            ),
            attPromise,
        ]).then(([reactionRows, replyRows, attRows]) => {
            const likeMap = {};
            const selfLiked = new Set();
            for (const r of reactionRows) {
                const mid = r.message_id && r.message_id[0];
                if (!mid) {
                    continue;
                }
                likeMap[mid] = (likeMap[mid] || 0) + 1;
                if (r.partner_id && r.partner_id[0] === this.state.currentPartnerId) {
                    selfLiked.add(mid);
                }
            }
            const replyCount = {};
            for (const r of replyRows) {
                const pid = r.parent_id && r.parent_id[0];
                if (pid) {
                    replyCount[pid] = (replyCount[pid] || 0) + 1;
                }
            }
            const attById = {};
            for (const a of attRows) {
                const mimetype = a.mimetype || "";
                attById[a.id] = {
                    id: a.id,
                    name: a.name || `lampiran-${a.id}`,
                    mimetype,
                    isImage: mimetype.startsWith("image/"),
                    url: `/web/content/${a.id}?download=true`,
                    imageUrl: `/web/image/${a.id}?max_width=1280&max_height=1280`,
                };
            }
            return base.map((m) => ({
                ...m,
                attachments: (m.attachmentIds || []).map((id) => attById[id]).filter(Boolean),
                likeCount: likeMap[m.id] || 0,
                liked: selfLiked.has(m.id),
                replies: replyCount[m.id] || 0,
            }));
        });
    }

    async _loadMessages(channelId, silent) {
        const channel = this.state.channelList.find((c) => c.id === channelId) || this.state.dmChannels.find((c) => c.id === channelId);
        if (channel && !channel.member) {
            // non-member: tidak bisa membaca pesan channel -- kosongkan diam-diam
            this.state.messages = [];
            this.state.messagesLoading = false;
            return;
        }
        if (!silent) {
            this.state.messagesLoading = true;
        }
        try {
            const rows = await this.orm.searchRead(
                "mail.message",
                [["model", "=", "discuss.channel"], ["res_id", "=", channelId], ["message_type", "=", "comment"]],
                ["id", "body", "author_id", "date", "parent_id", "attachment_ids"],
                { order: "id desc", limit: 60 }
            );
            const decorated = await this._decorateMessages(rows.reverse());
            const wasNearBottom = (() => {
                const el = this.chatBodyRef.el;
                if (!el) { return true; }
                return el.scrollHeight - el.scrollTop - el.clientHeight < 120;
            })();
            this.state.messages = decorated;
            if (!silent || wasNearBottom) {
                this._scrollChatToBottom(!silent);
            }
        } catch (e) {
            if (!silent) {
                this._fail(e, "Gagal memuat pesan.");
            }
        } finally {
            this.state.messagesLoading = false;
        }
    }

    async _loadKabar() {
        const readonlyChannels = this.state.channelList.filter((c) => c.isReadonly);
        this.state.kabarChannels = readonlyChannels;
        if (!readonlyChannels.length) {
            this.state.kabar = [];
            return;
        }
        try {
            const rows = await this.orm.searchRead(
                "mail.message",
                [
                    ["model", "=", "discuss.channel"],
                    ["res_id", "in", readonlyChannels.map((c) => c.id)],
                    ["message_type", "=", "comment"],
                ],
                ["id", "body", "author_id", "date", "res_id", "attachment_ids"],
                { order: "id desc", limit: 30 }
            );
            const channelName = {};
            for (const c of readonlyChannels) {
                channelName[c.id] = c.name;
            }
            const decorated = await this._decorateMessages(rows);
            const resIdById = {};
            for (const r of rows) {
                resIdById[r.id] = r.res_id;
            }
            this.state.kabar = decorated
                .map((m) => ({
                    ...m,
                    channelId: resIdById[m.id],
                    channelName: channelName[resIdById[m.id]] || "",
                }))
                .sort((a, b) => b.id - a.id);
        } catch (e) {
            this._fail(e, "Gagal memuat Kabar.");
        }
    }

    async _loadArticles() {
        this.state.articlesLoading = true;
        try {
            const rows = await this.orm.searchRead(
                "x_namlah.article",
                [],
                ["id", "x_title", "x_body", "x_channel_id", "x_author_id", "x_like_count", "x_comment_count", "create_date"],
                { order: "id desc", limit: 50 }
            );
            let likedIds = new Set();
            if (rows.length) {
                const likeRows = await this.orm.searchRead(
                    "x_namlah.article.like",
                    [["x_article_id", "in", rows.map((r) => r.id)], ["x_partner_id", "=", this.state.currentPartnerId]],
                    ["id", "x_article_id"]
                );
                likedIds = new Set(likeRows.map((r) => r.x_article_id && r.x_article_id[0]));
            }
            this.state.articles = rows.map((r) => ({
                id: r.id,
                title: r.x_title,
                excerpt: htmlToText(r.x_body).slice(0, 240),
                bodyHtml: r.x_body || "",
                channelId: r.x_channel_id ? r.x_channel_id[0] : false,
                channelName: r.x_channel_id ? r.x_channel_id[1] : "",
                author: r.x_author_id ? r.x_author_id[1] : "?",
                authorId: r.x_author_id ? r.x_author_id[0] : 0,
                likeCount: r.x_like_count || 0,
                commentCount: r.x_comment_count || 0,
                createDate: r.create_date,
                liked: likedIds.has(r.id),
            }));
        } catch (e) {
            this._fail(e, "Gagal memuat artikel.");
        } finally {
            this.state.articlesLoading = false;
        }
    }

    // ---------------------------------------------------------- anggota

    async _loadMembers() {
        this.state.membersLoading = true;
        try {
            const res = await rpc("/namlah/komunitas/members", {});
            if (res && res.ok === false) {
                this.state.members = [];
                return;
            }
            const members = (res && res.members) || [];
            this.state.members = members
                .map((m) => ({
                    id: m.id,
                    name: m.name || "",
                    login: m.login || "",
                    partnerId: m.partnerId || false,
                    isSelf: !!m.isSelf,
                    semutId: m.semutId || "",
                    koloni: m.koloni || "",
                    role: m.role || "",
                    sapaan: m.sapaan || "",
                }))
                .filter((m) => !m.isSelf);
            this.state.dmChannelIds = this.state.dmChannels.map((d) => d.id);
        } catch (e) {
            this._fail(e, "Gagal memuat direktori anggota.");
        } finally {
            this.state.membersLoading = false;
        }
    }

    koloniOptions() {
        const map = {};
        for (const m of this.state.members) {
            const k = m.koloni || "";
            map[k] = (map[k] || 0) + 1;
        }
        return Object.entries(map)
            .sort(([a], [b]) => (a || "Z").localeCompare(b || "Z"))
            .map(([koloni, count]) => ({ koloni, count }));
    }

    get filteredMembers() {
        const q = (this.state.memberQuery || "").trim().toLowerCase();
        const k = this.state.memberKoloni;
        return this.state.members.filter((m) => {
            if (k && m.koloni !== k) {
                return false;
            }
            if (!q) {
                return true;
            }
            const fields = `${m.name} ${m.login} ${m.semutId} ${m.koloni} ${m.role} ${m.sapaan}`.toLowerCase();
            return fields.includes(q);
        });
    }

    get filteredMessages() {
        const q = (this.state.messageQuery || "").trim().toLowerCase();
        if (!q) {
            return this.state.messages;
        }
        return this.state.messages.filter((m) => {
            const hay = `${m.author} ${m.bodyText || ""} ${(m.attachments || []).map((a) => a.name).join(" ")}`.toLowerCase();
            return hay.includes(q);
        });
    }

    roleBadge(role) {
        const map = {
            ratu: { label: "RATU SEMUT", cls: "nk_badge_ratu" },
            admin: { label: "ADMIN", cls: "nk_badge_admin" },
            kasir: { label: "KASIR", cls: "nk_badge_kasir" },
            kurir: { label: "KURIR", cls: "nk_badge_kurir" },
            member: { label: "MEMBER", cls: "nk_badge_member" },
        };
        return map[role] || { label: (role || "MEMBER").toUpperCase(), cls: "nk_badge_member" };
    }

    memberKoloniLabel(koloni) {
        return koloni ? `Koloni ${koloni}` : "Koloni Pusat";
    }

    async ensureDm(member) {
        if (!member || !member.partnerId) {
            this._fail(null, "Partner tidak valid.");
            return null;
        }
        try {
            // server-side get-or-create chat 1:1 (idempotent, tidak duplikat channel)
            const res = await rpc("/namlah/komunitas/dm", { partner_id: member.partnerId });
            if (!res || res.ok === false || !res.channelId) {
                this._fail(res && res.error ? res.error : null, "Gagal membuka chat dengan anggota.");
                return null;
            }
            return res.channelId;
        } catch (e) {
            this._fail(e, "Gagal membuka chat dengan anggota.");
            return null;
        }
    }

    async openMemberChat(member) {
        const channelId = await this.ensureDm(member);
        if (!channelId) {
            return;
        }
        const existing = this.state.dmChannels.find((d) => d.id === channelId);
        if (existing) {
            await this.openChannel(existing);
            return;
        }
        const fakeChannel = {
            id: channelId,
            name: member.name,
            description: "",
            isReadonly: false,
            channelType: "chat",
            memberCount: 2,
            categoryId: 0,
            categoryName: "",
            member: { memberId: 0, role: "", unread: 0 },
            unread: 0,
            lastMessage: null,
        };
        this.state.dmChannels = [...this.state.dmChannels, fakeChannel];
        await this.openChannel(fakeChannel);
        await this._loadChannels();
    }

    async callMember(member, kind) {
        const channelId = await this.ensureDm(member);
        if (!channelId) {
            return;
        }
        const existing = this.state.dmChannels.find((d) => d.id === channelId);
        if (existing) {
            await this.openChannel(existing);
        } else {
            const fakeChannel = {
                id: channelId,
                name: member.name,
                description: "",
                isReadonly: false,
                channelType: "chat",
                memberCount: 2,
                categoryId: 0,
                categoryName: "",
                member: { memberId: 0, role: "", unread: 0 },
                unread: 0,
                lastMessage: null,
            };
            this.state.dmChannels = [...this.state.dmChannels, fakeChannel];
            await this.openChannel(fakeChannel);
        }
        await this.toggleLivekitCall(kind);
    }

    // ------------------------------------------------------ interactions

    get kabarCanPost() {
        if (this.state.isAdmin || ["ratu", "admin"].includes(this.state.myRoleCode)) {
            return true;
        }
        return this.state.kabarChannels.some((c) => c.member && ["admin", "owner"].includes(c.member.role));
    }

    get kabarPostChannel() {
        // channel readonly pertama tempat user boleh posting (default: Kabar Koloni)
        if (this.state.isAdmin || ["ratu", "admin"].includes(this.state.myRoleCode)) {
            return this.state.kabarChannels[0] || null;
        }
        return this.state.kabarChannels.find((c) => c.member && ["admin", "owner"].includes(c.member.role)) || null;
    }

    canPostInChannel(channel) {
        if (!channel) {
            return false;
        }
        if (this.state.isAdmin || ["ratu", "admin"].includes(this.state.myRoleCode)) {
            return true;
        }
        if (channel.isReadonly) {
            return !!(channel.member && ["admin", "owner"].includes(channel.member.role));
        }
        return true;
    }

    // ------------------------------------------------------ calls (LiveKit)

    _initialsOfParticipant(p) {
        return initialsOf(p?.name || "P");
    }

    _lkParticipantList() {
        if (!this.lkRoom) {
            return [];
        }
        const LC = window.LivekitClient;
        const list = [];
        const local = this.lkRoom.localParticipant;
        const localMic = typeof local.getTrackPublication === "function" ? local.getTrackPublication("microphone") : null;
        const localCam = typeof local.getTrackPublication === "function" ? local.getTrackPublication("camera") : null;
        list.push({
            key: `${local.identity}:self`,
            identity: local.identity,
            name: local.name || local.identity,
            initials: this._initialsOfParticipant(local),
            isSelf: true,
            isMuted: !!(localMic && localMic.isMuted),
            isVideo: !!(localCam && localCam.track),
            videoTrack: localCam && localCam.track ? localCam.track : null,
            audioTrack: null,
        });
        for (const remote of this.lkRoom.remoteParticipants.values()) {
            const mic = typeof remote.getTrackPublication === "function" ? remote.getTrackPublication("microphone") : null;
            const cam = typeof remote.getTrackPublication === "function" ? remote.getTrackPublication("camera") : null;
            const micTrack = mic && mic.isSubscribed && mic.track ? mic.track : null;
            const camTrack = cam && cam.isSubscribed && cam.track ? cam.track : null;
            list.push({
                key: remote.identity,
                identity: remote.identity,
                name: remote.name || remote.identity,
                initials: this._initialsOfParticipant(remote),
                isSelf: false,
                isMuted: !!(mic && mic.isMuted),
                isVideo: !!camTrack,
                videoTrack: camTrack,
                audioTrack: micTrack,
            });
        }
        return list;
    }

    _syncLivekit() {
        this.state.lkParticipants = this._lkParticipantList();
        const lp = this.lkRoom?.localParticipant;
        const micPub = lp && typeof lp.getTrackPublication === "function" ? lp.getTrackPublication("microphone") : null;
        const camPub = lp && typeof lp.getTrackPublication === "function" ? lp.getTrackPublication("camera") : null;
        this.state.lkLocalMicOn = !!(micPub && micPub.track && !micPub.isMuted);
        this.state.lkLocalCameraOn = !!(camPub && camPub.track);
        if (this.lkRoom) {
            this.state.lkRoomActive = true;
            this.state.lkRoomCount = this.state.lkParticipants.length;
            this.state.lkRoomParticipants = this.state.lkParticipants.map((p) => ({
                identity: p.identity,
                name: p.name,
                isGuest: String(p.identity || "").startsWith("guest-"),
            }));
        }
    }

    async toggleLivekitCall(kind) {
        if (this.state.lkCallOpen || this.lkRoom) {
            if (this.state.lkKind === kind) {
                await this.leaveLivekitCall();
                return;
            }
            this.state.lkKind = kind;
            const lp = this.lkRoom?.localParticipant;
            if (lp) {
                try {
                    await lp.setMicrophoneEnabled(true);
                    await lp.setCameraEnabled(kind === "video");
                } catch (e) {
                    this._fail(e, "Gagal mengubah mode panggilan.");
                }
                this._syncLivekit();
            }
            return;
        }
        await this.ensureLivekitCall(kind);
    }

    async copyGuestLink() {
        const info = this.state.selectedChannel;
        if (!info || !info.id) {
            this._fail(null, "Pilih channel atau percakapan dulu.");
            return;
        }
        try {
            const resp = await fetch("/api/livekit/invite", {
                method: "POST",
                credentials: "same-origin",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ channelId: info.id }),
            });
            const data = await resp.json().catch(() => ({}));
            if (!resp.ok || !data || data.ok === false || !data.inviteUrl) {
                this._fail(null, "Gagal membuat tautan tamu (" + ((data && data.error) || resp.status) + ").");
                return;
            }
            await this._copyText(data.inviteUrl);
            this._showToast("Tautan tamu disalin. Bagikan ke orang yang ingin diundang.");
        } catch (e) {
            this._fail(e, "Gagal menyalin tautan tamu.");
        }
    }

    async _copyText(text) {
        try {
            if (navigator.clipboard && navigator.clipboard.writeText) {
                await navigator.clipboard.writeText(text);
                return;
            }
        } catch (_e) { /* lanjut ke fallback */ }
        const area = document.createElement("textarea");
        area.value = text;
        area.style.position = "fixed";
        area.style.opacity = "0";
        document.body.appendChild(area);
        area.select();
        try { document.execCommand("copy"); } finally { area.remove(); }
    }

    async ensureLivekitCall(kind) {
        const info = this.state.selectedChannel;
        if (!info) {
            return;
        }
        const LC = window.LivekitClient;
        if (!LC) {
            this._fail(null, "Klien LiveKit belum termuat di halaman ini.");
            return;
        }
        this.state.lkConnecting = true;
        try {
            const resp = await fetch("/api/livekit/token", {
                method: "POST",
                credentials: "same-origin",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ channelId: info.id }),
            });
            const data = await resp.json().catch(() => ({}));
            if (!resp.ok || !data || data.ok === false || !data.url || !data.token) {
                this._fail(null, "Gagal mengambil token LiveKit (" + ((data && data.error) || resp.status) + ").");
                this.state.lkConnecting = false;
                return;
            }
            const room = new LC.Room({ adaptiveStream: true, dynacast: true });
            this.lkRoom = room;
            const sync = () => this._syncLivekit();
            const eventNames = [
                "ParticipantConnected", "ParticipantDisconnected",
                "TrackPublished", "TrackSubscribed", "TrackSubscriptionFailed",
                "TrackUnpublished", "TrackUnsubscribed",
                "TrackMuted", "TrackUnmuted",
                "LocalTrackPublished", "LocalTrackUnpublished",
                "Disconnected",
            ];
            for (const name of eventNames) {
                const value = LC.RoomEvent && LC.RoomEvent[name] ? LC.RoomEvent[name] : name;
                try {
                    room.on(value, sync);
                } catch (_e) { /* abaikan event yang tidak ada */ }
            }
            await room.connect(data.url, data.token, { autoSubscribe: true });
            const localParticipant = room.localParticipant;
            if (kind === "voice") {
                await localParticipant.setMicrophoneEnabled(true);
                await localParticipant.setCameraEnabled(false);
            } else {
                await localParticipant.setMicrophoneEnabled(true);
                await localParticipant.setCameraEnabled(true);
            }
            this.state.lkKind = kind;
            this.state.lkCallOpen = true;
            this._syncLivekit();
            this._showToast(kind === "voice" ? "Panggilan suara dimulai." : "Panggilan video dimulai.");
        } catch (e) {
            this._fail(e, "Gagal memulai panggilan.");
            try {
                await this.lkRoom?.disconnect();
            } catch (_e) { /* abaikan */ }
            this.lkRoom = null;
            this.state.lkCallOpen = false;
            this.state.lkParticipants = [];
        } finally {
            this.state.lkConnecting = false;
        }
    }

    async leaveLivekitCall() {
        const room = this.lkRoom;
        this.lkRoom = null;
        this.state.lkCallOpen = false;
        this.state.lkParticipants = [];
        this._syncLivekit();
        if (!room) {
            await this._pollRoomStatus();
            return;
        }
        try {
            await room.disconnect();
        } catch (e) {
            this._fail(e, "Gagal mengakhiri panggilan.");
        }
        await this._pollRoomStatus();
    }

    async _pollRoomStatus() {
        const ch = this.state.selectedChannel;
        if (!ch || !ch.id || this.state.lkStatusPolling) {
            return;
        }
        const channelId = ch.id;
        this.state.lkStatusPolling = true;
        try {
            const resp = await fetch("/api/livekit/room-status", {
                method: "POST",
                credentials: "same-origin",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ channelId }),
            });
            const data = await resp.json().catch(() => ({}));
            if (!this.state.selectedChannel || this.state.selectedChannel.id !== channelId) {
                return;
            }
            if (resp.ok && data && data.ok) {
                this.state.lkRoomActive = !!data.active;
                this.state.lkRoomCount = Number(data.count || 0);
                this.state.lkRoomParticipants = Array.isArray(data.participants) ? data.participants : [];
            }
        } catch (_e) {
            // polling status tidak boleh mengganggu UI
        } finally {
            this.state.lkStatusPolling = false;
        }
    }

    async toggleLocalMic() {
        const lp = this.lkRoom?.localParticipant;
        if (!lp) {
            return;
        }
        const pub = typeof lp.getTrackPublication === "function" ? lp.getTrackPublication("microphone") : null;
        const on = !!(pub && pub.track && !pub.isMuted);
        try {
            await lp.setMicrophoneEnabled(!on);
        } catch (e) {
            this._fail(e, "Gagal mengubah mikrofon.");
        }
        this._syncLivekit();
    }

    async toggleLocalCamera() {
        const lp = this.lkRoom?.localParticipant;
        if (!lp) {
            return;
        }
        const pub = typeof lp.getTrackPublication === "function" ? lp.getTrackPublication("camera") : null;
        const on = !!(pub && pub.track);
        try {
            await lp.setCameraEnabled(!on);
            if (!on) {
                this.state.lkKind = "video";
            }
        } catch (e) {
            this._fail(e, "Gagal mengubah kamera.");
        }
        this._syncLivekit();
    }

    async _loadKelas() {
        this.state.kelasLoading = true;
        try {
            const rows = await this.orm.searchRead(
                "slide.channel",
                [["is_published", "=", true], ["active", "=", true]],
                ["id", "name", "description_short", "total_slides", "enroll", "channel_type", "total_views", "create_date"],
                { order: "id asc", limit: 100 }
            );
            let memberMap = {};
            try {
                const memberRows = await this.orm.searchRead(
                    "slide.channel.partner",
                    [["partner_id", "=", this.state.currentPartnerId]],
                    ["channel_id", "completion", "member_status", "completed_slides_count"]
                );
                for (const row of memberRows) {
                    const cid = row.channel_id && row.channel_id[0];
                    if (cid) {
                        memberMap[cid] = {
                            completion: Math.round(row.completion || 0),
                            completedSlides: row.completed_slides_count || 0,
                            status: row.member_status || "joined",
                        };
                    }
                }
            } catch (_e) {
                // ACL slide.channel.partner mungkin belum aktif -- lanjut tanpa progres
                memberMap = {};
            }
            this.state.kelasMembers = memberMap;
            this.state.kelasList = rows.map((r) => ({
                id: r.id,
                name: r.name,
                description: r.description_short || "",
                totalSlides: r.total_slides || 0,
                enroll: r.enroll || "public",
                channelType: r.channel_type || "training",
                totalViews: r.total_views || 0,
                createDate: r.create_date,
                member: memberMap[r.id] || null,
            }));
        } catch (e) {
            this._fail(e, "Gagal memuat kelas.");
        } finally {
            this.state.kelasLoading = false;
        }
    }

    async joinKelas(channel) {
        if (!channel || channel.enroll !== "public") {
            this._showToast("Kelas ini tidak terbuka untuk umum.");
            return;
        }
        try {
            await this.orm.create("slide.channel.partner", [
                {
                    channel_id: channel.id,
                    partner_id: this.state.currentPartnerId,
                    member_status: "joined",
                },
            ]);
            this._showToast(`Kamu terdaftar di "${channel.name}".`);
            await this._loadKelas();
        } catch (e) {
            this._fail(e, "Gagal mendaftar kelas.");
        }
    }

    async openKelas(channel) {
        // navigasi langsung ke halaman course eLearning yang ter-publish
        window.location.assign(`/slides/${channel.id}`);
    }

    channelsByCategory() {
        const q = (this.state.channelQuery || "").trim().toLowerCase();
        const groups = {};
        for (const ch of this.state.channelList) {
            if (q) {
                const hay = `${ch.name} ${ch.description || ""} ${ch.categoryName || ""}`.toLowerCase();
                if (!hay.includes(q)) {
                    continue;
                }
            }
            (groups[ch.categoryName] = groups[ch.categoryName] || []).push(ch);
        }
        return Object.entries(groups).sort(([a], [b]) => a.localeCompare(b));
    }

    _scrollChatToBottom(smooth) {
        const el = this.chatBodyRef.el;
        if (!el) {
            return;
        }
        window.requestAnimationFrame(() => {
            el.scrollTo({ top: el.scrollHeight, behavior: smooth ? "smooth" : "auto" });
        });
    }

    async openChannel(channel) {
        if (channel && channel.koloniCode && !this._koloniAllowed(channel.koloniCode)) {
            this._fail(null, "Channel ini di luar scope koloni Anda.");
            return;
        }
        this.state.selectedChannel = channel;
        this.state.tab = channel.channelType === "chat" ? "pesan" : "forum";
        this.state.threadOpen = false;
        this.state.threadParent = null;
        this.state.threadMessages = [];
        this.state.messageQuery = "";
        this.state.pendingAttachments = [];
        this.state.lkRoomActive = false;
        this.state.lkRoomCount = 0;
        this.state.lkRoomParticipants = [];
        await this.leaveLivekitCall();
        await this._loadMessages(channel.id);
        this._scrollChatToBottom(false);
        this._pollRoomStatus();
        try {
            await rpc("/namlah/komunitas/seen", { channel_id: channel.id });
            await this._loadChannels();
        } catch (_e) { /* abaikan */ }
    }

    async _openChannelById(channelId) {
        const ch = this.state.channelList.find((c) => c.id === channelId) || this.state.dmChannels.find((c) => c.id === channelId);
        if (ch) {
            await this.openChannel(ch);
        }
    }

    closeSelectedChannel() {
        this.state.selectedChannel = null;
        this.state.messages = [];
        this.state.threadOpen = false;
        this.state.threadParent = null;
        this.state.threadMessages = [];
        this.state.messageQuery = "";
        this.state.pendingAttachments = [];
        this.state.lkRoomActive = false;
        this.state.lkRoomCount = 0;
        this.state.lkRoomParticipants = [];
    }

    async joinSelectedChannel() {
        const ch = this.state.selectedChannel;
        if (!ch) {
            return;
        }
        try {
            await this.orm.call("discuss.channel", "channel_join", [[ch.id]]);
            this._showToast(`Kamu bergabung ke #${ch.name}`);
            await this._loadChannels();
            const refreshed = this.state.channelList.find((c) => c.id === ch.id);
            if (refreshed) {
                this.state.selectedChannel = refreshed;
                await this._loadMessages(ch.id);
            }
        } catch (e) {
            this._fail(e, "Gagal bergabung ke channel.");
        }
    }

    async leaveSelectedChannel() {
        const ch = this.state.selectedChannel;
        if (!ch) {
            return;
        }
        const memberId = ch.member && ch.member.memberId;
        if (!memberId) {
            return;
        }
        try {
            await this.orm.webUnlink("discuss.channel.member", [memberId]);
            this._showToast(`Kamu keluar dari #${ch.name}`);
            this.closeSelectedChannel();
            await this._loadChannels();
        } catch (e) {
            this._fail(e, "Gagal keluar dari channel.");
        }
    }

    async toggleMessageLike(message) {
        const action = message.liked ? "remove" : "add";
        // optimistic update
        message.liked = !message.liked;
        message.likeCount = Math.max(0, message.likeCount + (message.liked ? 1 : -1));
        try {
            await rpc("/mail/message/reaction", { action, content: "\u{1F44D}", message_id: message.id });
        } catch (e) {
            message.liked = !message.liked;
            message.likeCount = Math.max(0, message.likeCount + (message.liked ? 1 : -1));
            this._fail(e, "Gagal memproses like.");
        }
    }

    async deleteMessage(message) {
        if (!message || !message.isSelf) {
            return;
        }
        if (!window.confirm("Hapus pesan ini?")) {
            return;
        }
        try {
            await this.orm.unlink("mail.message", [message.id]);
            this._showToast("Pesan dihapus.");
            if (this.state.selectedChannel) {
                await this._loadMessages(this.state.selectedChannel.id, true);
            }
            if (this.state.threadOpen && this.state.threadParent) {
                await this._loadThread(this.state.threadParent.id);
            }
            if (this.state.tab === "kabar") {
                await this._loadKabar();
            }
            if (this.state.articleDetail) {
                await this._loadArticleComments(this.state.articleDetail.id);
            }
        } catch (e) {
            this._fail(e, "Gagal menghapus pesan. Pesan mungkin tidak bisa dihapus.");
        }
    }

    onChatComposerKeydown(ev) {
        if (ev.key === "Enter" && !ev.shiftKey) {
            ev.preventDefault();
            this.sendChatMessage();
        }
    }

    onReplyComposerKeydown(ev) {
        if (ev.key === "Enter" && !ev.shiftKey) {
            ev.preventDefault();
            this.sendThreadMessage();
        }
    }

    onArticleCommentKeydown(ev) {
        if (ev.key === "Enter" && !ev.shiftKey) {
            ev.preventDefault();
            this.postArticleComment();
        }
    }

    async _sendMessageOn(model, recordId, body, parentId, attachmentIds = []) {
        const kwargs = { body, message_type: "comment" };
        if (parentId) {
            kwargs.parent_id = parentId;
        }
        if (attachmentIds.length) {
            kwargs.attachment_ids = attachmentIds;
        }
        await this.orm.call(model, "message_post", [[recordId]], kwargs);
    }

    openChatFilePicker() {
        if (this.chatFileRef.el) {
            this.chatFileRef.el.click();
        }
    }

    removePendingAttachment(id) {
        this.state.pendingAttachments = this.state.pendingAttachments.filter((a) => a.id !== id);
    }

    async _readFileAsBase64(file) {
        return await new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => {
                const result = String(reader.result || "");
                const base64 = result.includes(",") ? result.split(",")[1] : result;
                resolve(base64);
            };
            reader.onerror = () => reject(reader.error || new Error("Gagal membaca file"));
            reader.readAsDataURL(file);
        });
    }

    async onChatFileChange(ev) {
        const files = Array.from((ev.target && ev.target.files) || []);
        ev.target.value = "";
        const ch = this.state.selectedChannel;
        if (!ch || !files.length) {
            return;
        }
        this.state.uploadingAttachment = true;
        try {
            for (const file of files) {
                if (file.size > 10 * 1024 * 1024) {
                    this._showToast(`File ${file.name} terlalu besar (maks 10MB).`);
                    continue;
                }
                const datas = await this._readFileAsBase64(file);
                const [attId] = await this.orm.create("ir.attachment", [{
                    name: file.name,
                    mimetype: file.type || "application/octet-stream",
                    datas,
                    res_model: "discuss.channel",
                    res_id: ch.id,
                }]);
                this.state.pendingAttachments = [...this.state.pendingAttachments, {
                    id: attId,
                    name: file.name,
                    mimetype: file.type || "application/octet-stream",
                    isImage: (file.type || "").startsWith("image/"),
                }];
            }
        } catch (e) {
            this._fail(e, "Gagal mengunggah lampiran.");
        } finally {
            this.state.uploadingAttachment = false;
        }
    }

    async sendChatMessage() {
        const ch = this.state.selectedChannel;
        const body = this.state.chatComposer.trim();
        const attachmentIds = this.state.pendingAttachments.map((a) => a.id);
        if (!ch || (!body && !attachmentIds.length)) {
            return;
        }
        if (!this.canPostInChannel(ch)) {
            this._fail(null, "Channel read-only -- kamu tidak bisa posting.");
            return;
        }
        const prev = this.state.chatComposer;
        const prevAtt = [...this.state.pendingAttachments];
        try {
            this.state.chatComposer = "";
            this.state.pendingAttachments = [];
            await this._sendMessageOn("discuss.channel", ch.id, body, false, attachmentIds);
            await this._loadMessages(ch.id);
            try {
                await rpc("/namlah/komunitas/seen", { channel_id: ch.id });
            } catch (_e) { /* abaikan */ }
            await this._loadChannels();
        } catch (e) {
            this.state.chatComposer = prev;
            this.state.pendingAttachments = prevAtt;
            this._fail(e, "Gagal mengirim pesan.");
        }
    }

    async sendKabarMessage() {
        const target = this.kabarPostChannel;
        const body = this.state.kabarComposer.trim();
        if (!target || !body) {
            return;
        }
        const prev = this.state.kabarComposer;
        try {
            this.state.kabarComposer = "";
            await this._sendMessageOn("discuss.channel", target.id, body, false);
            this._showToast(`Pengumuman terkirim ke #${target.name}`);
            await this._loadKabar();
            await this._loadChannels();
        } catch (e) {
            this.state.kabarComposer = prev;
            this._fail(e, "Gagal mengirim pengumuman.");
        }
    }

    // --------------------------------------------------- thread replies

    async openThread(message) {
        this.state.threadOpen = true;
        this.state.threadParent = message;
        this.state.replyComposer = "";
        await this._loadThread(message.id);
    }

    async _loadThread(parentId) {
        try {
            const rows = await this.orm.searchRead(
                "mail.message",
                [["parent_id", "=", parentId], ["message_type", "=", "comment"]],
                ["id", "body", "author_id", "date", "parent_id", "attachment_ids"],
                { order: "id asc", limit: 100 }
            );
            this.state.threadMessages = await this._decorateMessages(rows);
        } catch (e) {
            this._fail(e, "Gagal memuat balasan.");
        }
    }

    closeThread() {
        this.state.threadOpen = false;
        this.state.threadParent = null;
        this.state.threadMessages = [];
    }

    async sendThreadMessage() {
        const parent = this.state.threadParent;
        const body = this.state.replyComposer.trim();
        if (!parent || !body) {
            return;
        }
        const ch = this.state.selectedChannel;
        const prev = this.state.replyComposer;
        try {
            this.state.replyComposer = "";
            await this._sendMessageOn("discuss.channel", ch.id, body, parent.id);
            await this._loadThread(parent.id);
            await this._loadMessages(ch.id, true);
        } catch (e) {
            this.state.replyComposer = prev;
            this._fail(e, "Gagal mengirim balasan.");
        }
    }

    // ------------------------------------------------------------- kabar

    // kabar feed: pola sama dengan pesan channel, hanya read-only channel.
    // Like & reply di feed didelegasikan ke pesan terkait.

    async likeKabar(message) {
        await this.toggleMessageLike(message);
        const entry = this.state.kabar.find((m) => m.id === message.id);
        if (entry) {
            entry.liked = message.liked;
            entry.likeCount = message.likeCount;
        }
    }

    async replyFromKabar(message) {
        // buka channel asal + thread pesan tersebut
        const target = this.state.channelList.find((c) => c.id === message.channelId);
        if (target) {
            await this.openChannel(target);
            const loaded = this.state.messages.find((m) => m.id === message.id);
            if (loaded) {
                await this.openThread(loaded);
            }
        }
    }

    // ----------------------------------------------------------- artikel

    openArticleForm() {
        this.state.articleForm = { title: "", channelId: "", body: "" };
        this.state.articleFormError = "";
        this.state.showArticleForm = true;
    }

    closeArticleForm() {
        this.state.showArticleForm = false;
    }

    async createArticle() {
        const title = this.state.articleForm.title.trim();
        const bodyRaw = this.state.articleForm.body.trim();
        if (!title) {
            this.state.articleFormError = "Judul wajib diisi.";
            return;
        }
        if (!bodyRaw) {
            this.state.articleFormError = "Isi artikel wajib diisi.";
            return;
        }
        try {
            this.state.articleFormError = "";
            const vals = {
                x_title: title,
                x_body: textToHtml(bodyRaw),
            };
            if (this.state.articleForm.channelId) {
                vals.x_channel_id = parseInt(this.state.articleForm.channelId, 10);
            }
            const [id] = await this.orm.create("x_namlah.article", [vals]);
            this.state.showArticleForm = false;
            this._showToast("Artikel berhasil dipublikasikan.");
            await Promise.all([this._loadArticles(), this._loadKabar(), this._loadChannels()]);
            const created = this.state.articles.find((a) => a.id === id);
            if (created) {
                await this.openArticleDetail(created);
            }
        } catch (e) {
            this.state.articleFormError = String((e && e.message) || e);
        }
    }

    async openArticleDetail(article) {
        this.state.articleDetail = { ...article };
        this.state.articleCommentComposer = "";
        this.state.articleComments = [];
        await this._loadArticleComments(article.id);
    }

    closeArticleDetail() {
        this.state.articleDetail = null;
        this.state.articleComments = [];
    }

    async _loadArticleComments(articleId) {
        try {
            const rows = await this.orm.searchRead(
                "mail.message",
                [
                    ["model", "=", "x_namlah.article"],
                    ["res_id", "=", articleId],
                    ["message_type", "=", "comment"],
                ],
                ["id", "body", "author_id", "date", "parent_id", "attachment_ids"],
                { order: "id asc", limit: 100 }
            );
            this.state.articleComments = await this._decorateMessages(rows);
        } catch (e) {
            this._fail(e, "Gagal memuat komentar.");
        }
    }

    async toggleArticleLike(article) {
        // optimistic update
        article.liked = !article.liked;
        article.likeCount = Math.max(0, article.likeCount + (article.liked ? 1 : -1));
        try {
            if (article.liked) {
                await this.orm.create("x_namlah.article.like", [
                    { x_article_id: article.id, x_partner_id: this.state.currentPartnerId },
                ]);
            } else {
                const mine = await this.orm.searchRead(
                    "x_namlah.article.like",
                    [["x_article_id", "=", article.id], ["x_partner_id", "=", this.state.currentPartnerId]],
                    ["id"]
                );
                if (mine.length) {
                    await this.orm.webUnlink("x_namlah.article.like", mine.map((m) => m.id));
                }
            }
        } catch (e) {
            article.liked = !article.liked;
            article.likeCount = Math.max(0, article.likeCount + (article.liked ? 1 : -1));
            this._fail(e, "Gagal memproses like.");
        }
    }

    async postArticleComment() {
        const article = this.state.articleDetail;
        const body = this.state.articleCommentComposer.trim();
        if (!article || !body) {
            return;
        }
        const prev = this.state.articleCommentComposer;
        try {
            this.state.articleCommentComposer = "";
            await this._sendMessageOn("x_namlah.article", article.id, body, false);
            await this._loadArticleComments(article.id);
            const [fresh] = await this.orm.read("x_namlah.article", [article.id], ["x_comment_count", "x_like_count"]);
            this.state.articleDetail = {
                ...this.state.articleDetail,
                commentCount: (fresh && fresh.x_comment_count) || this.state.articleDetail.commentCount + 1,
                likeCount: (fresh && fresh.x_like_count) ?? this.state.articleDetail.likeCount,
            };
            const entry = this.state.articles.find((a) => a.id === article.id);
            if (entry) {
                entry.commentCount = this.state.articleDetail.commentCount;
            }
        } catch (e) {
            this.state.articleCommentComposer = prev;
            this._fail(e, "Gagal mengirim komentar.");
        }
    }

    // ----------------------------------------------------------- channel

    openChannelForm() {
        this.state.channelForm = { name: "", description: "", categoryId: "" };
        this.state.channelFormError = "";
        this.state.showChannelForm = true;
    }

    async createChannel() {
        const name = this.state.channelForm.name.trim();
        if (!name) {
            this.state.channelFormError = "Nama channel wajib diisi.";
            return;
        }
        try {
            const vals = {
                name,
                description: this.state.channelForm.description.trim(),
                channel_type: "channel",
                is_readonly: false,
            };
            if (this.state.channelForm.categoryId) {
                vals.discuss_category_id = parseInt(this.state.channelForm.categoryId, 10);
            }
            const [id] = await this.orm.create("discuss.channel", [vals]);
            this.state.showChannelForm = false;
            this._showToast(`Channel #${name} dibuat.`);
            await this._loadChannels();
            await this._openChannelById(id);
        } catch (e) {
            this.state.channelFormError = String((e && e.message) || e);
        }
    }

    async openApp(actionId) {
        try {
            await this.action.doAction(actionId);
        } catch (e) {
            this._fail(e, "Gagal membuka modul.");
        }
    }

    setTab(tab) {
        this.state.tab = tab;
        if (tab !== "forum" && tab !== "pesan") {
            this.state.threadOpen = false;
        }
    }

    async refresh() {
        this.state.error = "";
        await this._reloadAll();
        if (this.state.tab === "forum" || this.state.tab === "pesan") {
            if (this.state.selectedChannel) {
                await this.openChannel(this.state.selectedChannel);
            }
        }
        this._showToast("Dimuat ulang.");
    }
}

registry.category("actions").add("namlah_discuss.komunitas", NamlahKomunitas);
