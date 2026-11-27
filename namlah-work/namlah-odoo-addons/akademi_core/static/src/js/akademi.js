/* Namlah Akademi — interaksi pemutar lesson.
 * Skor, status kunci, dan karma ditentukan server. Klien hanya mengirim
 * jawaban dan menampilkan apa yang dikembalikan server.
 */
(function () {
    'use strict';

    var app = document.querySelector('[data-akademi-app]');
    if (!app) {
        return;
    }

    var apiBase = app.getAttribute('data-api-base') || '/api/akademi/v1';
    var lessonId = parseInt(app.getAttribute('data-lesson-id') || '0', 10);
    var courseId = parseInt(app.getAttribute('data-course-id') || '0', 10);
    var queueKey = 'akademi.attempt.queue';
    var OFFLINE_TEXT = 'Koneksi putus. Jawabanmu sudah tersimpan di perangkat dan dikirim saat online lagi.';
    var CONFIDENCE = ['', 'Tebakan', 'Kurang yakin', 'Cukup yakin', 'Yakin', 'Sangat yakin'];

    var question = document.querySelector('.nm-question');
    var form = document.getElementById('nm-answer-form');
    var sessionUuid = '';
    var startedAt = Date.now();
    var busy = false;
    var steps = [];
    var stepIndex = 0;

    function byId(id) {
        return document.getElementById(id);
    }

    function asText(value) {
        if (value === null || value === undefined) {
            return '';
        }
        return typeof value === 'string' ? value : String(value);
    }

    function htmlToText(html) {
        if (!html) {
            return '';
        }
        var parsed = new DOMParser().parseFromString(String(html), 'text/html');
        return parsed.body.textContent || '';
    }

    function newKey() {
        if (window.crypto && typeof window.crypto.randomUUID === 'function') {
            return window.crypto.randomUUID();
        }
        var bytes = new Uint8Array(16);
        window.crypto.getRandomValues(bytes);
        bytes[6] = (bytes[6] & 0x0f) | 0x40;
        bytes[8] = (bytes[8] & 0x3f) | 0x80;
        var hex = Array.prototype.map.call(bytes, function (byte) {
            return ('0' + byte.toString(16)).slice(-2);
        }).join('');
        return hex.slice(0, 8) + '-' + hex.slice(8, 12) + '-' + hex.slice(12, 16) + '-' +
            hex.slice(16, 20) + '-' + hex.slice(20);
    }

    function headers(extra) {
        var result = { 'Content-Type': 'application/json' };
        var token = window.odoo && window.odoo.csrf_token;
        if (token) {
            result['X-CSRF-Token'] = token;
        }
        if (extra) {
            Object.keys(extra).forEach(function (name) {
                result[name] = extra[name];
            });
        }
        return result;
    }

    function requestJSON(url, options) {
        var settings = Object.assign({ credentials: 'same-origin' }, options || {});
        return fetch(url, settings).then(function (response) {
            return response.text().then(function (text) {
                var data = null;
                if (text) {
                    try {
                        data = JSON.parse(text);
                    } catch (error) {
                        data = null;
                    }
                }
                if (!response.ok) {
                    var failure = new Error('HTTP ' + response.status);
                    failure.status = response.status;
                    failure.data = data;
                    throw failure;
                }
                return data || {};
            });
        });
    }

    function setSaveStatus(text) {
        var node = byId('nm-save-status');
        if (node) {
            node.textContent = text;
        }
    }

    function setOffline(show) {
        var node = byId('nm-offline');
        if (!node) {
            return;
        }
        node.textContent = show ? OFFLINE_TEXT : '';
        node.hidden = !show;
    }

    function readQueue() {
        try {
            var rows = JSON.parse(window.localStorage.getItem(queueKey) || '[]');
            return Array.isArray(rows) ? rows : [];
        } catch (error) {
            return [];
        }
    }

    function writeQueue(rows) {
        try {
            window.localStorage.setItem(queueKey, JSON.stringify(rows.slice(0, 50)));
        } catch (error) {
            setSaveStatus('Belum tersimpan · Coba lagi');
        }
    }

    function enqueue(entry) {
        var rows = readQueue();
        rows.push(entry);
        writeQueue(rows);
        setSaveStatus('Belum tersimpan · Coba lagi');
        setOffline(true);
    }

    function removeQueued(key) {
        writeQueue(readQueue().filter(function (entry) {
            return entry.key !== key;
        }));
    }

    function postJSON(url, body, key) {
        return requestJSON(url, {
            method: 'POST',
            headers: headers({ 'Idempotency-Key': key }),
            body: JSON.stringify(body)
        });
    }

    function addRecommendation(item) {
        var list = byId('nm-remedial-list');
        if (!list || !item) {
            return;
        }
        var row = document.createElement('li');
        var reason = asText(item.reason || item.name || 'Buka pelajaran prasyarat.');
        var rawId = item.lesson_id || item.id;
        var lesson = parseInt(rawId, 10);
        if (lesson > 0) {
            var link = document.createElement('a');
            link.href = '/akademi/lesson/' + lesson;
            link.textContent = reason;
            row.appendChild(link);
        } else {
            row.textContent = reason;
        }
        if (item.est_min) {
            var estimate = document.createElement('span');
            estimate.textContent = ' · ≈ ' + asText(item.est_min) + ' menit';
            row.appendChild(estimate);
        }
        list.appendChild(row);
    }

    function loadRecommendations() {
        if (!courseId) {
            return;
        }
        var url = apiBase + '/remediation/recommendations?course_id=' + encodeURIComponent(courseId);
        requestJSON(url, { method: 'GET' }).then(function (data) {
            var panel = byId('nm-remedial');
            var list = byId('nm-remedial-list');
            if (!panel || !list) {
                return;
            }
            var rows = Array.isArray(data) ? data : (data && data.recommendations) || [];
            if (!rows.length) {
                var note = document.createElement('li');
                note.textContent = 'Tanya guru pembimbing jika rekomendasi belum tersedia.';
                list.appendChild(note);
            } else {
                rows.forEach(addRecommendation);
            }
            panel.hidden = false;
        }).catch(function () {
            var list = byId('nm-remedial-list');
            if (list && !list.children.length) {
                var note = document.createElement('li');
                note.textContent = 'Rekomendasi belum tersedia. Kembali ke peta jalur untuk memilih pelajaran prasyarat.';
                list.appendChild(note);
            }
        });
    }

    function handleGate(data) {
        var panel = byId('nm-remedial');
        if (!panel) {
            return;
        }
        var code = data && data.code;
        if (code !== 'PREREQUISITE_UNMET') {
            if (code) {
                setSaveStatus('Permintaan ditolak: ' + asText(code) + '.');
            }
            return;
        }
        panel.setAttribute('data-gate-code', code);
        var reason = byId('nm-remedial-reason');
        if (reason) {
            reason.textContent = asText(data.reason || 'Prasyarat belum terpenuhi.');
        }
        var list = byId('nm-remedial-list');
        if (list) {
            list.textContent = '';
        }
        var rows = data.recommendations || [];
        if (rows.length) {
            rows.forEach(addRecommendation);
        } else {
            loadRecommendations();
        }
        panel.hidden = false;
        var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        panel.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
    }

    function renderHints(data) {
        var nodes = document.querySelectorAll('.nm-hint');
        if (!nodes.length) {
            return;
        }
        var hints = data.hints !== undefined ? data.hints : data.hint;
        if (Array.isArray(hints)) {
            hints.forEach(function (item, index) {
                var node = nodes[index];
                var text = typeof item === 'string' ? item : (item && (item.text || item.hint)) || '';
                if (node && text) {
                    node.querySelector('.nm-hint__text').textContent = asText(text);
                    node.hidden = false;
                }
            });
            return;
        }
        if (hints && typeof hints === 'object') {
            var level = parseInt(hints.level || hints.unlocked_level, 10);
            var text = hints.text || hints.hint || '';
            var node = nodes[level - 1];
            if (node && text) {
                node.querySelector('.nm-hint__text').textContent = asText(text);
                node.hidden = false;
            }
        }
    }

    function showStep() {
        var count = byId('nm-step-count');
        var text = byId('nm-step-text');
        if (!steps.length || !count || !text) {
            return;
        }
        count.textContent = 'Langkah ' + (stepIndex + 1) + ' dari ' + steps.length;
        text.textContent = steps[stepIndex] || '';
    }

    function renderExplanation(data) {
        var panel = byId('nm-explanation');
        if (!panel) {
            return;
        }
        var raw = data.explanation_steps || data.explanation || [];
        if (typeof raw === 'string') {
            raw = [raw];
        }
        if (!raw.length && data.explanation_html) {
            raw = [htmlToText(data.explanation_html)];
        }
        steps = [];
        raw.forEach(function (item) {
            var text = typeof item === 'string' ? item :
                (item && (item.text || item.body || item.title)) || '';
            if (text) {
                steps.push(htmlToText(text));
            }
        });
        if (!steps.length) {
            return;
        }
        stepIndex = 0;
        showStep();
        panel.hidden = false;
    }

    function renderFeedback(data) {
        var box = byId('nm-feedback');
        if (!box) {
            return;
        }
        var feedback = data.feedback || data.feedback_json || {};
        if (typeof feedback === 'string') {
            feedback = { reason: feedback };
        }
        var reasons = [];
        ['reason', 'evidence', 'correction', 'result', 'next'].forEach(function (field) {
            if (feedback[field]) {
                reasons.push(asText(feedback[field]));
            }
        });
        if (!reasons.length && data.feedback_html) {
            reasons.push(htmlToText(data.feedback_html));
        }
        if (!reasons.length && feedback.message) {
            reasons.push(asText(feedback.message));
        }
        var title = byId('nm-feedback-title');
        var list = byId('nm-feedback-reasons');
        var chip = byId('nm-feedback-karma');
        if (title) {
            title.textContent = 'Umpan balik';
        }
        if (list) {
            list.textContent = '';
            reasons.forEach(function (text) {
                var item = document.createElement('li');
                item.textContent = text;
                list.appendChild(item);
            });
        }
        if (chip) {
            var awarded = data.karma_awarded !== undefined ? data.karma_awarded : data.karma;
            chip.textContent = awarded ? asText(awarded) + ' karma' : '';
        }
        box.hidden = false;
        renderHints(data);
        renderExplanation(data);
    }

    function ensureSession() {
        if (sessionUuid) {
            return Promise.resolve(sessionUuid);
        }
        var url = apiBase + '/lessons/' + lessonId + '/start';
        return postJSON(url, {}, newKey()).then(function (data) {
            sessionUuid = data.session_uuid || '';
            return sessionUuid;
        });
    }

    function flushQueue() {
        var rows = readQueue();
        if (!rows.length || !navigator.onLine) {
            return Promise.resolve();
        }
        var entry = rows[0];
        return postJSON(entry.url, entry.body, entry.key).then(function (data) {
            removeQueued(entry.key);
            renderFeedback(data);
            setSaveStatus('Tersimpan ✓');
            setOffline(readQueue().length > 0);
            return flushQueue();
        }).catch(function (error) {
            if (error && error.status === 403) {
                removeQueued(entry.key);
                handleGate(error.data);
                return flushQueue();
            }
            setSaveStatus('Belum tersimpan · Coba lagi');
            setOffline(true);
            return undefined;
        });
    }

    function readAnswer() {
        var type = question ? question.getAttribute('data-type') : '';
        var checked = form ? form.querySelector('input[name="answer"]:checked') : null;
        if (checked) {
            return { key: checked.value };
        }
        if (type === 'numeric_unit' || type === 'sim_param') {
            var valueNode = byId('nm-answer-value');
            var unitNode = byId('nm-answer-unit');
            var answer = { value: valueNode ? valueNode.value : '' };
            if (unitNode) {
                answer.unit = unitNode.value;
            }
            return answer;
        }
        if (type === 'short_reasoning') {
            var reasonNode = byId('nm-answer-reason');
            return { text: reasonNode ? reasonNode.value : '' };
        }
        return {};
    }

    function submitAttempt(skip) {
        if (!form || !question || busy) {
            return;
        }
        var problemId = parseInt(question.getAttribute('data-problem-id'), 10);
        if (!problemId) {
            return;
        }
        var confidenceNode = byId('nm-confidence');
        var body = {
            session_uuid: sessionUuid,
            answer: skip ? { skip: true } : readAnswer(),
            confidence: confidenceNode ? parseInt(confidenceNode.value, 10) : 3,
            duration_ms: Math.max(0, Date.now() - startedAt),
            occurred_at: new Date().toISOString()
        };
        var key = newKey();
        var url = apiBase + '/problems/' + problemId + '/attempts';
        busy = true;
        setSaveStatus('Menyimpan…');

        ensureSession().then(function (session) {
            body.session_uuid = session || '';
            if (!navigator.onLine) {
                enqueue({ key: key, url: url, body: body });
                throw { offline: true };
            }
            return postJSON(url, body, key);
        }).then(function (data) {
            renderFeedback(data);
            setSaveStatus('Tersimpan ✓');
            setOffline(false);
        }).catch(function (error) {
            if (error && error.status === 403) {
                handleGate(error.data);
                setSaveStatus('Prasyarat belum terpenuhi.');
                return;
            }
            if (!error || !error.offline) {
                enqueue({ key: key, url: url, body: body });
            }
        }).then(function () {
            busy = false;
        });
    }

    function requestHint() {
        if (!question || busy) {
            return;
        }
        var problemId = parseInt(question.getAttribute('data-problem-id'), 10);
        if (!problemId) {
            return;
        }
        var level = document.querySelectorAll('.nm-hint:not([hidden])').length + 1;
        if (level > 3) {
            setSaveStatus('Semua petunjuk sudah dibuka.');
            return;
        }
        var url = apiBase + '/problems/' + problemId + '/hints';
        setSaveStatus('Menyimpan…');
        postJSON(url, { level: level }, newKey()).then(function (data) {
            renderHints(data);
            setSaveStatus('Tersimpan ✓');
        }).catch(function (error) {
            if (error && error.status === 403) {
                handleGate(error.data);
                return;
            }
            setSaveStatus('Petunjuk belum tersedia dari server.');
        });
    }

    if (form) {
        form.addEventListener('submit', function (event) {
            event.preventDefault();
            submitAttempt(false);
        });
    }

    var skipButton = byId('nm-skip');
    if (skipButton) {
        skipButton.addEventListener('click', function () {
            submitAttempt(true);
        });
    }

    var hintButton = byId('nm-hint-button');
    if (hintButton) {
        hintButton.addEventListener('click', requestHint);
    }

    var confidenceNode = byId('nm-confidence');
    var confidenceValue = byId('nm-confidence-value');
    if (confidenceNode && confidenceValue) {
        confidenceNode.addEventListener('input', function () {
            confidenceValue.textContent = CONFIDENCE[parseInt(confidenceNode.value, 10)] || '';
        });
    }

    var previousStep = byId('nm-step-prev');
    var nextStep = byId('nm-step-next');
    if (previousStep) {
        previousStep.addEventListener('click', function () {
            if (stepIndex > 0) {
                stepIndex -= 1;
                showStep();
            }
        });
    }
    if (nextStep) {
        nextStep.addEventListener('click', function () {
            if (stepIndex < steps.length - 1) {
                stepIndex += 1;
                showStep();
            }
        });
    }

    document.addEventListener('keydown', function (event) {
        if (event.target && /INPUT|TEXTAREA|SELECT/.test(event.target.tagName)) {
            return;
        }
        var key = event.key;
        if (key >= '1' && key <= '9' && form) {
            var options = form.querySelectorAll('input[type="radio"]');
            var option = options[parseInt(key, 10) - 1];
            if (option) {
                option.checked = true;
                option.focus();
                event.preventDefault();
            }
            return;
        }
        if ((key === 'h' || key === 'H') && hintButton) {
            hintButton.click();
            event.preventDefault();
            return;
        }
        if (key === 'Escape') {
            document.querySelectorAll('.nm-hint[open]').forEach(function (node) {
                node.open = false;
            });
            return;
        }
        var panel = byId('nm-explanation');
        if (panel && !panel.hidden) {
            if (key === 'ArrowLeft' && previousStep) {
                previousStep.click();
                event.preventDefault();
            } else if (key === 'ArrowRight' && nextStep) {
                nextStep.click();
                event.preventDefault();
            }
        }
    });

    window.addEventListener('online', function () {
        setOffline(false);
        flushQueue();
    });
    window.addEventListener('offline', function () {
        setOffline(true);
    });
    if (navigator.onLine === false) {
        setOffline(true);
    }
    flushQueue();
}());
