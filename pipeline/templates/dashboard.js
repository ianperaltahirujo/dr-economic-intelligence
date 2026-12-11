// Interactions for the generated dashboard. write_html.py inlines this file into
// docs/index.html. Every figure and status is rendered by Python; nothing here
// classifies or recalculates an indicator.
(function () {
    'use strict';
    var root = document.documentElement;
    var themeListeners = [];
    var chart = null;

    function $(sel, el) { return (el || document).querySelector(sel); }
    function $$(sel, el) { return Array.prototype.slice.call((el || document).querySelectorAll(sel)); }
    function css(name) { return getComputedStyle(root).getPropertyValue(name).trim(); }
    function isDark() { return root.getAttribute('data-theme') === 'dark'; }
    function reducedMotion() { return matchMedia('(prefers-reduced-motion: reduce)').matches; }

    // ── Theme ────────────────────────────────────────────────────────────────
    function wireTheme() {
        var btn = $('#theme');
        function label() {
            var text = isDark() ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro';
            btn.setAttribute('aria-label', text);
            btn.title = text;
        }
        label();
        btn.addEventListener('click', function () {
            var next = isDark() ? 'light' : 'dark';
            root.setAttribute('data-theme', next);
            try { localStorage.setItem('dr-ei-theme', next); } catch (e) {}
            label();
            themeListeners.forEach(function (f) { f(); });
        });
    }

    // ── Header video ─────────────────────────────────────────────────────────
    // Only the video for the active theme loads and plays.
    function syncVideo() {
        var show = $(isDark() ? '.v-dark' : '.v-light'), hide = $(isDark() ? '.v-light' : '.v-dark');
        hide.pause();
        if (show.preload !== 'auto') { show.preload = 'auto'; show.load(); }
        if (!reducedMotion()) show.play().catch(function () {});
    }

    // Plain background up to the logo, then a diagonal fade into the video (top to bottom when stacked).
    function placeFade() {
        var head = $('.report-head').getBoundingClientRect(), logo = $('.report-head .logo').getBoundingClientRect();
        var info = $('.report-head .fields > div').getBoundingClientRect();
        var stacked = info.top >= logo.bottom, deg = stacked ? 180 : 105;
        var dx = Math.sin(deg * Math.PI / 180), dy = -Math.cos(deg * Math.PI / 180);
        var len = Math.abs(head.width * dx) + Math.abs(head.height * dy);
        function at(x, y) { return (x - head.left - head.width / 2) * dx + (y - head.top - head.height / 2) * dy + len / 2; }
        var from = stacked ? at(logo.left, logo.bottom + 6) : at(logo.right + 6, logo.bottom);
        var to = Math.max(from + 90, stacked ? at(info.left, info.bottom + 30) : at(info.left + 180, info.top));
        var mask = 'linear-gradient(' + deg + 'deg, transparent ' + Math.round(from) + 'px, #000 ' + Math.round(to) + 'px)';
        var bg = $('.head-bg');
        bg.style.webkitMaskImage = mask;
        bg.style.maskImage = mask;
    }

    // ── Indicator table ──────────────────────────────────────────────────────
    function filter(status) {
        var shown = 0;
        $$('#rows tr.row').forEach(function (tr) {
            var match = status === 'all' || tr.dataset.status === status;
            tr.hidden = !match;
            tr.nextElementSibling.hidden = !match || $('button', tr).getAttribute('aria-expanded') !== 'true';
            if (match) shown += 1;
        });
        $$('#filters button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.filter === status)); });
        $('#empty').hidden = shown > 0;
        $('#empty').textContent = status === 'stress' ? 'Ningún indicador supera el umbral de alerta esta semana.' : 'Ningún indicador está en vigilancia en este período.';
    }

    function wireTable() {
        $$('#rows tr.row').forEach(function (tr) {
            tr.addEventListener('click', function () {
                var btn = $('button', tr), open = btn.getAttribute('aria-expanded') !== 'true';
                btn.setAttribute('aria-expanded', String(open));
                tr.nextElementSibling.hidden = !open;
            });
        });
        $$('#filters button').forEach(function (b) { b.addEventListener('click', function () { filter(b.dataset.filter); }); });
        $$('#tally button').forEach(function (b) {
            b.addEventListener('click', function () {
                filter(b.dataset.jump);
                $('#indicadores').scrollIntoView();
                $$('#rows tr.row:not([hidden])').forEach(function (tr) { tr.classList.remove('flash'); void tr.offsetWidth; tr.classList.add('flash'); });
            });
        });
    }

    // ── History chart ────────────────────────────────────────────────────────
    // One line, dash pattern per segment. Range buttons carry data-range (0 = all).
    // Every array is read at (index + offset), so they cannot drift apart.
    function history(canvas) {
        var C = JSON.parse($('#chart-data').textContent);
        var MODERATE = Number(canvas.dataset.moderate), HIGH = Number(canvas.dataset.high), FULL = Number(canvas.dataset.components);
        var total = C.values.length, offset = 0, range = 36;
        if (!total) return;
        // The readout rests on the last month that has every indicator, not on a partial estimate.
        var rest = C.estimated.lastIndexOf(false);
        if (rest < 0) rest = total - 1;
        var cursor = rest;

        function band(v) { return v >= HIGH ? 'Alerta' : (v >= MODERATE ? 'Moderado' : 'Normal'); }
        function kind(i) { return C.estimated[i] ? 'est' : (C.provisional[i] ? 'prov' : 'ok'); }
        function note(i) {
            if (i === C.current) return 'Estimación del mes en curso, ' + C.coverageN[i] + ' de ' + FULL + ' indicadores con dato del mes';
            if (C.estimated[i]) return 'Índice estimado, ' + C.coverageN[i] + ' de ' + FULL + ' indicadores';
            if (C.provisional[i]) return 'Avance Estimado';
            return 'Cifra completa, ' + FULL + ' de ' + FULL;
        }
        function show(abs) {
            cursor = Math.max(offset, Math.min(total - 1, abs));
            $('#readout').innerHTML = '<span class="v">' + C.values[cursor].toFixed(1) + '</span><b>' + C.labels[cursor] + '</b><span>' +
                band(C.values[cursor]) + '</span><span class="note">' + note(cursor) + '</span>';
        }
        function segDash(ctx) {
            var a = kind(ctx.p0DataIndex + offset), b = kind(ctx.p1DataIndex + offset);
            if (a === 'est' || b === 'est') return [2, 4];
            if (a === 'prov' || b === 'prov') return [8, 5];
            return undefined;
        }
        var zones = {
            id: 'zones',
            beforeDatasetsDraw: function (c) {
                var x = c.ctx, area = c.chartArea, y = c.scales.y;
                x.save();
                [[HIGH, 100, '--zone-alert'], [MODERATE, HIGH, '--zone-watch']].forEach(function (z) {
                    var top = y.getPixelForValue(z[1]), bottom = y.getPixelForValue(z[0]);
                    x.fillStyle = css(z[2]) || 'rgba(0,0,0,.06)';
                    x.fillRect(area.left, top, area.width, bottom - top);
                });
                x.font = '12px Haffer, sans-serif';
                x.fillStyle = css('--muted');
                if (c.width > 640) {
                    x.fillText('Alerta desde ' + HIGH, area.right + 10, y.getPixelForValue(HIGH) - 4);
                    x.fillText('Moderado desde ' + MODERATE, area.right + 10, y.getPixelForValue(MODERATE) + 10);
                }
                x.restore();
            }
        };

        function build() {
            if (chart) chart.destroy();
            offset = range ? Math.max(0, total - range) : 0;
            var values = C.values.slice(offset);
            var many = values.length > 80;
            var colors = values.map(function (v) { return v >= HIGH ? css('--alert') : css('--accent'); });
            chart = new Chart(canvas.getContext('2d'), {
                type: 'line',
                data: {
                    labels: C.labels.slice(offset),
                    datasets: [{
                        data: values,
                        borderColor: css('--accent'),
                        borderWidth: 2,
                        tension: 0,
                        pointRadius: values.map(function (_, i) { return many ? 0 : (kind(i + offset) === 'est' ? 2.5 : 3.5); }),
                        pointHoverRadius: 6,
                        pointBorderColor: colors,
                        pointBackgroundColor: values.map(function (_, i) { return kind(i + offset) === 'ok' ? colors[i] : css('--paper'); }),
                        segment: { borderDash: segDash }
                    }]
                },
                plugins: [zones],
                options: {
                    responsive: true, maintainAspectRatio: false, animation: false,
                    layout: { padding: { right: canvas.parentNode.clientWidth > 640 ? 134 : 4 } },
                    interaction: { intersect: false, mode: 'index' },
                    onHover: function (e, els) { if (els.length) show(els[0].index + offset); },
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            backgroundColor: '#10202E', padding: 10, displayColors: false,
                            callbacks: {
                                label: function (t) {
                                    var i = t.dataIndex + offset, v = t.parsed.y;
                                    if (i === C.current) return 'Estimación del mes en curso: ' + v + ' / 100';
                                    if (C.estimated[i]) return 'Índice estimado: ' + v + ' / 100 (' + C.coverageN[i] + ' de ' + FULL + ' indicadores)';
                                    if (C.provisional[i]) return 'Índice: ' + v + ' / 100 (Avance Estimado)';
                                    return 'Índice: ' + v + ' / 100';
                                }
                            }
                        },
                        zoom: { zoom: { wheel: { enabled: true }, pinch: { enabled: true }, mode: 'x' }, pan: { enabled: true, mode: 'x' } }
                    },
                    scales: {
                        x: { grid: { display: false }, border: { color: css('--rule-strong') }, ticks: { color: css('--muted'), font: { family: 'Haffer', size: 12 }, maxRotation: 0, autoSkipPadding: 18 } },
                        y: { min: 0, max: 100, grid: { color: css('--rule') }, border: { display: false }, ticks: { color: css('--muted'), font: { family: 'Haffer', size: 12 }, stepSize: 25 } }
                    }
                }
            });
            show(rest);
        }

        $$('[data-range]').forEach(function (b) {
            b.addEventListener('click', function () {
                range = Number(b.dataset.range);
                $$('[data-range]').forEach(function (o) { o.setAttribute('aria-pressed', String(o === b)); });
                build();
            });
        });
        canvas.addEventListener('dblclick', function () { if (chart.resetZoom) chart.resetZoom(); });
        canvas.addEventListener('mouseleave', function () { show(rest); });
        canvas.addEventListener('keydown', function (e) {
            if (e.key === 'ArrowLeft') { e.preventDefault(); show(cursor - 1); }
            if (e.key === 'ArrowRight') { e.preventDefault(); show(cursor + 1); }
        });
        themeListeners.push(build);
        // Wait for the brand font so canvas text does not fall back.
        (document.fonts ? document.fonts.ready : Promise.resolve()).then(build);
    }

    // ── Navigation ───────────────────────────────────────────────────────────
    // Marks the link of the section being read, and shows the score and back-to-top once past the result.
    function wireScroll() {
        var pairs = $$('#nav a').map(function (a) { return [a, $(a.getAttribute('href'))]; }).filter(function (p) { return p[1]; });
        function update() {
            var current = pairs[0];
            pairs.forEach(function (p) { if (p[1].getBoundingClientRect().top < 160) current = p; });
            if (innerHeight + scrollY >= document.body.scrollHeight - 4) current = pairs[pairs.length - 1];
            pairs.forEach(function (p) { if (p === current) p[0].setAttribute('aria-current', 'location'); else p[0].removeAttribute('aria-current'); });
            $('#mini').classList.toggle('show', $('#resultado').getBoundingClientRect().bottom < 60);
            $('#up').classList.toggle('show', scrollY > 600);
        }
        addEventListener('scroll', update, { passive: true });
        update();
        $('#up').addEventListener('click', function () { scrollTo({ top: 0, behavior: reducedMotion() ? 'auto' : 'smooth' }); });
    }

    // ── Printing ─────────────────────────────────────────────────────────────
    // Print in the light palette with the context details open, then restore.
    function wirePrint() {
        var wasDark = false, opened = [];
        addEventListener('beforeprint', function () {
            wasDark = isDark();
            if (wasDark) { root.setAttribute('data-theme', 'light'); themeListeners.forEach(function (f) { f(); }); }
            opened = $$('details:not([open])');
            opened.forEach(function (d) { d.open = true; });
            if (chart) chart.resize(700, 260);
        });
        addEventListener('afterprint', function () {
            opened.forEach(function (d) { d.open = false; });
            if (wasDark) { root.setAttribute('data-theme', 'dark'); themeListeners.forEach(function (f) { f(); }); }
            if (chart) chart.resize();
        });
    }

    wireTheme();
    wireTable();
    wireScroll();
    wirePrint();
    syncVideo();
    themeListeners.push(syncVideo);
    new ResizeObserver(placeFade).observe($('.report-head'));
    new ResizeObserver(placeFade).observe($('.report-head .fields'));
    if (document.fonts) document.fonts.ready.then(placeFade);
    if (window.Chart) history($('#chart'));
})();
