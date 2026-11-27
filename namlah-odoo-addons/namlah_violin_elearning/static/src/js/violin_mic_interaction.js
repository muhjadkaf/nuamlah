/* Violin Mic Interaction — native Odoo website interaction (no frameworks) */
import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";

var NAMES_SHARP = ['C', 'C\u266F', 'D', 'D\u266F', 'E', 'F', 'F\u266F', 'G', 'G\u266F', 'A', 'A\u266F', 'B'];
var NAT_PC = [0, 2, 4, 5, 7, 9, 11];
var REL = { C: 0, D: 1, E: 2, F: 3, G: 4, A: 5, B: 6 };
var E4_ABS = 4 * 7 + REL.E;

var PLAYALONG = {
    ode: { label: 'Ode to Joy', seq: [59,59,60,62,62,60,59,57,55,55,57,59,59,57,57,59,59,60,62,62,60,59,57,55,55,57,59,57,55,55] },
    hijaz: { label: 'Alur Hijaz', seq: [62,63,66,67,69,70,72,74,72,70,69,67,66,63,62] },
    twinkle: { label: 'Twinkle Twinkle', seq: [62,62,69,69,71,71,69,71,71,69,69,67,67,66,66,62,62,69,69,71,71,69] }
};
var TES_KEY = 'biola_tes_nada_v1';

function freqFromBuf(buf, sampleRate) {
    var SIZE = buf.length, i, lag;
    var rms = 0;
    for (i = 0; i < SIZE; i++) rms += buf[i] * buf[i];
    rms = Math.sqrt(rms / SIZE);
    if (rms < 0.008) return -1;
    var minLag = Math.floor(sampleRate / 1400), maxLag = Math.floor(sampleRate / 65);
    var bestLag = -1, bestCorr = 0, corr = new Float32Array(maxLag + 2);
    for (lag = minLag; lag <= maxLag; lag++) {
        var c = 0, e = 0;
        for (i = 0; i < SIZE - lag; i++) {
            c += buf[i] * buf[i + lag];
            e += buf[i] * buf[i] + buf[i + lag] * buf[i + lag];
        }
        corr[lag] = e > 0 ? (2 * c) / e : 0;
        if (corr[lag] > bestCorr) { bestCorr = corr[lag]; bestLag = lag; }
    }
    if (bestCorr < 0.6 || bestLag < 2) return -1;
    var y1 = corr[bestLag - 1], y2 = corr[bestLag], y3 = corr[bestLag + 1];
    var d = (y3 - y1) / (2 * (2 * y2 - y1 - y3));
    var refined = isFinite(d) ? bestLag + d : bestLag;
    return sampleRate / refined;
}

function noteName(m) { return NAMES_SHARP[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1); }
function noteWithOctave(m) { return NAMES_SHARP[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1); }

export class ViolinMicInteraction extends Interaction {
    static selector = ".js_violin_mic";

    setup() {
        this.micOn = false;
        this.stream = null;
        this.ac = null;
        this.analyser = null;
        this.buf = null;
        this.raf = null;
        this.midi = -1;
        this.stable = 0;
        this.mode = "tuner";
        this.tes = { correct: 0, total: 0, streak: 0, best: 0 };
        this.targetMidi = 69;
        this.pa = null;
        this.paIndex = 0;

        try {
            var saved = window.localStorage.getItem(TES_KEY);
            if (saved) this.tes = JSON.parse(saved);
        } catch (e) { /* abaikan */ }

        this.$toggle = this.el.querySelector(".lv-mic-toggle");
        this.$state = this.el.querySelector(".lv-mic-state");
        this.$note = this.el.querySelector(".lv-mic-note");
        this.$freq = this.el.querySelector(".lv-mic-freq");
        this.$needle = this.el.querySelector(".lv-needle");
        this.$staff = this.el.querySelector(".lv-mic-staff");
        this.$targets = this.el.querySelectorAll(".lv-mic-tes");
        this.$panes = {
            tuner: this.el.querySelector(".lv-mic-tuner"),
            tes: this.el.querySelector(".lv-mic-tes"),
            playalong: this.el.querySelector(".lv-mic-playalong"),
        };
        this.$tesTarget = this.el.querySelector(".lv-tes-target");
        this.$tesScore = this.el.querySelector(".lv-tes-score");
        this.$chips = this.el.querySelector(".lv-chips");
        this.$progress = this.el.querySelector(".lv-progress");
        this.$feedback = this.el.querySelector(".lv-feedback");
    }

    start() {
        this.addListener(this.$toggle, "click", this.onToggle.bind(this));
        this.el.querySelectorAll(".lv-mic-mode").forEach((btn) => {
            this.addListener(btn, "click", () => this.setMode(btn.dataset.mode));
        });
        this.el.querySelectorAll(".lv-tes-next").forEach((btn) => {
            this.addListener(btn, "click", () => this.newTarget());
        });
        this.el.querySelectorAll(".lv-tes-reset").forEach((btn) => {
            this.addListener(btn, "click", () => {
                this.tes = { correct: 0, total: 0, streak: 0, best: 0 };
                this.saveTes();
                this.renderTesScore();
            });
        });
        this.el.querySelectorAll(".lv-playalong-btn").forEach((btn) => {
            this.addListener(btn, "click", () => this.startPlayAlong(btn.dataset.song));
        });
        this.renderTesScore();
        this.newTarget();
        this.setMode("tuner");
    }

    async onToggle() {
        if (this.micOn) { this.stopMic(); return; }
        await this.startMic();
    }

    async startMic() {
        try {
            this.stream = await navigator.mediaDevices.getUserMedia({
                audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
            });
            this.ac = new (window.AudioContext || window.webkitAudioContext)();
            if (this.ac.state === "suspended") await this.ac.resume();
            this.analyser = this.ac.createAnalyser();
            this.analyser.fftSize = 2048;
            this.buf = new Float32Array(this.analyser.fftSize);
            this.ac.createMediaStreamSource(this.stream).connect(this.analyser);
            this.micOn = true;
            this.$toggle.textContent = "Matikan Mic";
            this.$state.textContent = "mic aktif — mainkan nada!";
            this.loop();
        } catch (err) {
            this.$state.textContent = "mic gagal: " + (err && err.message ? err.message : "izin ditolak / perlu HTTPS atau localhost");
        }
    }

    stopMic() {
        this.micOn = false;
        if (this.raf) cancelAnimationFrame(this.raf);
        if (this.stream) this.stream.getTracks().forEach((t) => t.stop());
        if (this.ac) this.ac.close();
        this.stream = this.ac = this.analyser = this.buf = null;
        this.$toggle.textContent = "Nyalakan Mic";
        this.$state.textContent = "mic mati";
        this.$note.textContent = "—";
        this.$freq.textContent = "0 Hz • 0¢";
        if (this.$needle) this.$needle.style.left = "50%";
        if (this.$staff) this.$staff.innerHTML = "";
    }

    loop() {
        if (!this.micOn) return;
        this.analyser.getFloatTimeDomainData(this.buf);
        var freq = freqFromBuf(this.buf, this.ac.sampleRate);
        if (freq > 0) {
            var midi = Math.round(69 + 12 * Math.log2(freq / 440));
            var ref = 440 * Math.pow(2, (midi - 69) / 12);
            var cents = Math.round(1200 * Math.log2(freq / ref));
            this.midi = midi;
            this.stable = this.stable + 1;
            this.$note.textContent = noteWithOctave(midi);
            this.$freq.textContent = Math.round(freq) + " Hz • " + (cents >= 0 ? "+" : "") + cents + "¢";
            if (this.$needle) {
                var pos = 50 + (cents / 50) * 50;
                this.$needle.style.left = Math.max(0, Math.min(100, pos)) + "%";
                this.$needle.classList.toggle("in-tune", Math.abs(cents) <= 10);
            }
            this.renderStaff(midi);
            this.tesCheck(midi, cents);
            this.paCheck(midi, cents);
        } else {
            this.midi = -1;
            this.stable = 0;
        }
        this.raf = requestAnimationFrame(this.loop.bind(this));
    }

    renderStaff(midi) {
        if (!this.$staff) return;
        var pc = ((midi % 12) + 12) % 12;
        var octave = Math.floor(midi / 12) - 1;
        var letter = NAMES_SHARP[pc].charAt(0);
        var acc = NAMES_SHARP[pc].length > 1 ? '\u266F' : '';
        var abs = octave * 7 + REL[letter];
        var y = 124 - 10 * (abs - E4_ABS);
        var parts = [
            '<line x1="0" y1="44" x2="560" y2="44" stroke="#5f3820" stroke-width="1.6"/>',
            '<line x1="0" y1="64" x2="560" y2="64" stroke="#5f3820" stroke-width="1.6"/>',
            '<line x1="0" y1="84" x2="560" y2="84" stroke="#5f3820" stroke-width="1.6"/>',
            '<line x1="0" y1="104" x2="560" y2="104" stroke="#5f3820" stroke-width="1.6"/>',
            '<line x1="0" y1="124" x2="560" y2="124" stroke="#5f3820" stroke-width="1.6"/>',
            '<text x="8" y="116" font-size="84" fill="#241207">\u{1D11E}</text>',
        ];
        if ((y < 44 && (y - 44) % 20 === 0) || (y > 124 && (y - 124) % 20 === 0)) {
            parts.push('<line x1="238" y1="' + y + '" x2="322" y2="' + y + '" stroke="#5f3820" stroke-width="1.6"/>');
        }
        if (acc) parts.push('<text x="238" y="' + (y + 6) + '" font-size="20" fill="#241207">' + acc + '</text>');
        parts.push('<ellipse cx="280" cy="' + y + '" rx="10" ry="7.4" transform="rotate(-18 280 ' + y + ')" fill="#241207"/>');
        parts.push(y < 84
            ? '<line x1="272" y1="' + y + '" x2="272" y2="' + (y + 34) + '" stroke="#241207" stroke-width="2"/>'
            : '<line x1="288" y1="' + y + '" x2="288" y2="' + (y - 34) + '" stroke="#241207" stroke-width="2"/>');
        this.$staff.innerHTML = parts.join('');
    }

    setMode(mode) {
        this.mode = mode;
        this.el.querySelectorAll(".lv-mic-mode").forEach((b) => b.classList.toggle("active", b.dataset.mode === mode));
        Object.keys(this.$panes).forEach((key) => {
            if (this.$panes[key]) this.$panes[key].hidden = key !== mode;
        });
    }

    tesCheck(midi, cents) {
        if (this.mode !== "tes" || !this.$tesTarget) return;
        if (midi === this.targetMidi && Math.abs(cents) <= 20 && this.stable >= 2) {
            this.tes.total += 1;
            this.tes.correct += 1;
            this.tes.streak += 1;
            if (this.tes.streak > this.tes.best) this.tes.best = this.tes.streak;
            this.saveTes();
            this.renderTesScore();
            this.newTarget();
            this.stable = 0;
        }
    }

    renderTesScore() {
        if (!this.$tesScore) return;
        var acc = this.tes.total ? Math.round((this.tes.correct / this.tes.total) * 100) : 0;
        this.$tesScore.innerHTML = "Benar: <strong>" + this.tes.correct + "</strong> / " + this.tes.total
            + " &#183; Akurasi: <strong>" + acc + "%</strong> &#183; Streak: <strong>" + this.tes.streak
            + "</strong> &#183; Terbaik: <strong>" + this.tes.best + "</strong>";
    }

    newTarget() {
        this.targetMidi = 55 + Math.floor(Math.random() * 34);
        if (this.$tesTarget) this.$tesTarget.textContent = noteWithOctave(this.targetMidi);
    }

    saveTes() {
        try { window.localStorage.setItem(TES_KEY, JSON.stringify(this.tes)); } catch (e) { /* abaikan */ }
    }

    startPlayAlong(song) {
        this.setMode("playalong");
        var preset = PLAYALONG[song];
        if (!preset) {
            if (this.$feedback) this.$feedback.textContent = "Lagu tidak dikenal.";
            return;
        }
        this.pa = preset;
        this.paIndex = 0;
        if (this.$feedback) {
            this.$feedback.textContent = "Mainkan " + this.pa.label + " di biola…";
            this.$feedback.className = "lv-feedback";
        }
        this.renderChips();
    }

    renderChips() {
        if (!this.$chips || !this.pa) return;
        this.$chips.innerHTML = "";
        this.pa.seq.forEach((m, i) => {
            var chip = document.createElement("span");
            chip.className = "lv-chip" + (i < this.paIndex ? " done" : (i === this.paIndex ? " current" : ""));
            chip.textContent = noteWithOctave(m);
            this.$chips.appendChild(chip);
        });
        if (this.$progress) this.$progress.innerHTML = "Progress: <strong>" + this.paIndex + "</strong> / " + this.pa.seq.length;
    }

    paCheck(midi, cents) {
        if (this.mode !== "playalong" || !this.pa) return;
        var expected = this.pa.seq[this.paIndex];
        if (expected === undefined) return;
        if (midi === expected && Math.abs(cents) <= 45 && this.stable >= 2) {
            this.paIndex += 1;
            this.stable = 0;
            this.renderChips();
            if (this.$feedback) {
                if (this.paIndex >= this.pa.seq.length) {
                    this.$feedback.textContent = "\u{1F389} Selesai! Kamu main bareng " + this.pa.label + "!";
                    this.$feedback.className = "lv-feedback ok";
                } else {
                    this.$feedback.textContent = "\u2713 " + noteWithOctave(expected) + " — lanjut!";
                    this.$feedback.className = "lv-feedback ok";
                }
            }
        }
    }
}

registry.category("public.interactions").add("namlah_violin.mic", ViolinMicInteraction);
