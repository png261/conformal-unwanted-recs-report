/* Interactive parts of the slides. Plain JS + SVG, no chart library. */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const el = (tag, attrs = {}, parent) => {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  const fmt = (v, d = 2) => (v == null || isNaN(v) ? "–" : Number(v).toFixed(d));
  const pct = (v, d = 1) => fmt(v, d) + "%";

  /* ---------- generic line chart with crosshair tooltip ---------- */
  function lineChart(container, opt) {
    container.innerHTML = "";
    container.classList.add("chart");
    const W = opt.width || 640, H = opt.height || 300;
    const m = { l: 56, r: opt.endLabels ? 110 : 16, t: 12, b: 42 };
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": opt.title || "chart" }, container);
    const [x0, x1] = opt.xDomain, [y0, y1] = opt.yDomain;
    const X = (x) => m.l + ((x - x0) / (x1 - x0)) * (W - m.l - m.r);
    const Y = (y) => H - m.b - ((y - y0) / (y1 - y0)) * (H - m.t - m.b);
    const ax = el("g", { class: "axis" }, svg);
    (opt.yTicks || []).forEach((t) => {
      el("line", { class: "gridline", x1: m.l, x2: W - m.r, y1: Y(t), y2: Y(t) }, ax);
      const tx = el("text", { x: m.l - 8, y: Y(t) + 4, "text-anchor": "end" }, ax); tx.textContent = opt.yFmt ? opt.yFmt(t) : t;
    });
    (opt.xTicks || []).forEach((t) => {
      const tx = el("text", { x: X(t), y: H - m.b + 18, "text-anchor": "middle" }, ax); tx.textContent = opt.xFmt ? opt.xFmt(t) : t;
    });
    el("line", { class: "domain", x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b }, ax);
    const xl = el("text", { class: "lbl", x: (m.l + W - m.r) / 2, y: H - 4, "text-anchor": "middle" }, svg); xl.textContent = opt.xLabel || "";
    const yl = el("text", { class: "lbl", x: 14, y: (H - m.b + m.t) / 2, "text-anchor": "middle", transform: `rotate(-90 14 ${(H - m.b + m.t) / 2})` }, svg); yl.textContent = opt.yLabel || "";
    (opt.refLines || []).forEach((r) => {
      el("path", { class: "ref", d: r.points.map((p, i) => (i ? "L" : "M") + X(p.x) + " " + Y(p.y)).join(" ") }, svg);
      if (r.label) { const lp = r.points[r.points.length - 1]; const t = el("text", { class: "lbl", x: X(lp.x) - 4, y: Y(lp.y) - 6, "text-anchor": "end" }, svg); t.textContent = r.label; }
    });
    opt.series.forEach((s) => {
      const pts = s.points.filter((p) => p.y != null && !isNaN(p.y));
      el("path", { class: "series", stroke: s.color, d: pts.map((p, i) => (i ? "L" : "M") + X(p.x) + " " + Y(p.y)).join(" ") }, svg);
      if (opt.endLabels && pts.length) {
        const lp = pts[pts.length - 1];
        const t = el("text", { class: "endlabel", x: X(lp.x) + 6, y: Y(lp.y) + 4 }, svg); t.textContent = s.name;
      }
    });
    if (opt.marker != null) el("line", { class: "marker", x1: X(opt.marker), x2: X(opt.marker), y1: m.t, y2: H - m.b }, svg);
    (opt.dots || []).forEach((d) => el("circle", { class: "dot", cx: X(d.x), cy: Y(d.y), r: 5, fill: d.color }, svg));

    // hover layer
    const tip = document.createElement("div"); tip.className = "tooltip"; container.appendChild(tip);
    const cross = el("line", { class: "marker", y1: m.t, y2: H - m.b, style: "display:none" }, svg);
    const hit = el("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent" }, svg);
    const xs = opt.series[0].points.map((p) => p.x);
    hit.addEventListener("mousemove", (ev) => {
      const pt = svg.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY;
      const loc = pt.matrixTransform(svg.getScreenCTM().inverse());
      const xv = x0 + ((loc.x - m.l) / (W - m.l - m.r)) * (x1 - x0);
      let bi = 0; xs.forEach((x, i) => { if (Math.abs(x - xv) < Math.abs(xs[bi] - xv)) bi = i; });
      cross.setAttribute("x1", X(xs[bi])); cross.setAttribute("x2", X(xs[bi])); cross.style.display = "";
      const rows = opt.series.map((s) => { const p = s.points[bi]; return p && p.y != null ? `<div><span class="sw" style="background:${s.color}"></span>${s.name}: <b>${opt.yFmt ? opt.yFmt(p.y, true) : fmt(p.y)}</b></div>` : ""; }).join("");
      tip.innerHTML = `<div>${opt.xName || "x"}: <b>${opt.xFmt ? opt.xFmt(xs[bi], true) : fmt(xs[bi])}</b></div>` + rows;
      const box = container.getBoundingClientRect();
      const scale = box.width / container.offsetWidth || 1;
      let left = (ev.clientX - box.left) / scale + 14, top = (ev.clientY - box.top) / scale + 10;
      tip.style.display = "block";
      if (left + tip.offsetWidth > container.offsetWidth) left -= tip.offsetWidth + 28;
      tip.style.left = left + "px"; tip.style.top = top + "px";
    });
    hit.addEventListener("mouseleave", () => { tip.style.display = "none"; cross.style.display = "none"; });
  }
  function legend(container, series) {
    container.className = "legend";
    container.innerHTML = series.map((s) => `<span style="--c:${s.color}">${s.name}</span>`).join("");
  }
  function segmented(container, options, value, onChange) {
    container.className = "seg";
    container.innerHTML = options.map((o) => `<button type="button" data-v="${o.v}" aria-pressed="${o.v === value}">${o.label}</button>`).join("");
    container.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => {
      container.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b));
      onChange(b.dataset.v);
    }));
  }

  /* ---------- Demo 1: drag lambda, Remove vs Replace (toy data) ---------- */
  function demoLambda() {
    const root = document.getElementById("demo-lambda"); if (!root) return;
    const K = 5;
    const cands = [
      { id: "V1", s: 0.92, f: 9.1, h: 0 }, { id: "V2", s: 0.35, f: 8.8, h: 1 }, { id: "V3", s: 0.81, f: 8.2, h: 0 },
      { id: "V4", s: 0.58, f: 7.9, h: 0 }, { id: "V5", s: 0.22, f: 7.5, h: 1 }, { id: "V6", s: 0.74, f: 7.0, h: 0 },
      { id: "V7", s: 0.41, f: 6.4, h: 0 },
    ];
    const watched = [ { id: "X1", w: 95, f: 6.8 }, { id: "X2", w: 60, f: 6.0 }, { id: "X3", w: 5, f: 5.8 } ];
    const lam = root.querySelector("input[name=lambda]"), lamOut = root.querySelector("output[name=lambda]");
    let beta = 0;
    segmented(root.querySelector(".beta"), [{ v: "0", label: "β = 0%" }, { v: "50", label: "β = 50%" }], "0", (v) => { beta = +v; draw(); });
    const card = (c, cls, tag) => `<div class="item ${cls}"><span>${c.id}${c.s != null ? " · s=" + c.s.toFixed(2) : ""} · f=${c.f.toFixed(1)}</span><span class="tag">${tag}</span></div>`;
    function draw() {
      const L = +lam.value; lamOut.value = L.toFixed(2);
      const byF = (a, b) => b.f - a.f;
      const pool = cands.slice().sort(byF);
      const kept = pool.filter((c) => c.s >= L);
      const remove = kept.slice(0, K);
      const safe = watched.filter((x) => x.w > beta).map((x) => ({ ...x, s: null, safe: true }));
      const replace = kept.concat(safe).sort(byF).slice(0, K);
      const risk = (list) => list.filter((c) => c.h).length / K;
      const listHTML = (list) => list.map((c) => c.safe ? card(c, "safe", "↺ đã xem, W%=" + c.w + "%") : c.h ? card(c, "harm", "⚠ bị báo cáo") : card(c, "", "")).join("") +
        Array.from({ length: K - list.length }, () => `<div class="item empty">— trống —</div>`).join("");
      root.querySelector(".cands").innerHTML = pool.map((c) => card(c, (c.h ? "harm " : "") + (c.s < L ? "out" : ""), c.h ? "⚠ bị báo cáo" : "")).join("") +
        `<div class="muted" style="margin-top:.4em">Video đã xem: ${watched.map((x) => `${x.id} (W%=${x.w}%)${x.w > beta ? "" : " ✗"}`).join(", ")}</div>`;
      root.querySelector(".remove").innerHTML = listHTML(remove) + `<div class="stat">Số video: <b>${remove.length}/${K}</b> · Rủi ro: <b>${(risk(remove) * 100).toFixed(0)}%</b></div>`;
      root.querySelector(".replace").innerHTML = listHTML(replace) + `<div class="stat">Số video: <b>${replace.length}/${K}</b> · Rủi ro: <b>${(risk(replace) * 100).toFixed(0)}%</b></div>`;
    }
    lam.addEventListener("input", draw); draw();
  }

  /* ---------- Demo 2: choose lambda-hat by conformal risk control (simulated) ---------- */
  function mulberry32(a) { return function () { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  function demoCalib() {
    const root = document.getElementById("demo-calib"); if (!root) return;
    const K = 10, GRID = Array.from({ length: 101 }, (_, i) => i / 100);
    const rnd = mulberry32(2025);
    const makeUser = () => Array.from({ length: K }, () => { const s = rnd(); return { s, h: rnd() < 0.3 * Math.pow(1 - s, 3) ? 1 : 0 }; });
    const calib = Array.from({ length: 2000 }, makeUser), test = Array.from({ length: 5000 }, makeUser);
    const riskAt = (users, L) => users.reduce((acc, u) => acc + u.filter((it) => it.s >= L && it.h).length / K, 0) / users.length;
    const keptAt = (users, L) => users.reduce((acc, u) => acc + u.filter((it) => it.s >= L).length, 0) / users.length;
    const testRisk = GRID.map((L) => riskAt(test, L)), testKept = GRID.map((L) => keptAt(test, L));
    const cache = {};
    const curve = (n) => cache[n] || (cache[n] = GRID.map((L) => riskAt(calib.slice(0, n), L)));
    const a = root.querySelector("input[name=alpha]"), aOut = root.querySelector("output[name=alpha]");
    let n = 50;
    segmented(root.querySelector(".n"), [10, 50, 200, 2000].map((v) => ({ v: String(v), label: "n = " + v })), "50", (v) => { n = +v; draw(); });
    function draw() {
      const alpha = +a.value; aOut.value = (alpha * 100).toFixed(1) + "%";
      const R = curve(n), adj = R.map((r) => (n / (n + 1)) * r + 1 / (n + 1));
      let li = GRID.findIndex((_, i) => adj[i] <= alpha); if (li < 0) li = GRID.length - 1;
      const S = [
        { name: "R̂(λ): rủi ro đo trên tập calibration", color: css("--series-1"), points: GRID.map((x, i) => ({ x, y: R[i] * 100 })) },
        { name: "R̂ đã cộng khoản dự phòng", color: css("--series-2"), points: GRID.map((x, i) => ({ x, y: adj[i] * 100 })) },
      ];
      legend(root.querySelector(".legend"), S);
      lineChart(root.querySelector(".plot"), {
        series: S, xDomain: [0, 1], yDomain: [0, 12], xTicks: [0, 0.2, 0.4, 0.6, 0.8, 1], yTicks: [0, 3, 6, 9, 12],
        xFmt: (v) => fmt(v, 2), yFmt: (v, tip) => tip ? fmt(v, 2) + "%" : v + "%", xLabel: "Ngưỡng λ", yLabel: "Rủi ro", xName: "λ",
        refLines: [{ points: [{ x: 0, y: alpha * 100 }, { x: 1, y: alpha * 100 }], label: "α" }], marker: GRID[li], height: 270,
      });
      const tr = testRisk[li] * 100;
      root.querySelector(".readout").innerHTML = `<table>
        <tr><td>Khoản dự phòng 1/(n+1)</td><td class="num"><b>${fmt(100 / (n + 1), 2)}%</b></td></tr>
        <tr><td>Ngưỡng được chọn λ̂</td><td class="num"><b>${fmt(GRID[li], 2)}</b></td></tr>
        <tr><td>Số video còn lại (trên ${K})</td><td class="num"><b>${fmt(testKept[li], 1)}</b></td></tr>
        <tr><td>Rủi ro trên người dùng mới</td><td class="num"><b class="${tr <= alpha * 100 + 1e-9 ? "ok" : "bad"}">${fmt(tr, 2)}%</b> ${tr <= alpha * 100 + 1e-9 ? "≤ α ✓" : "> α ✗"}</td></tr>
      </table>`;
    }
    a.addEventListener("input", draw); draw();
  }

  /* ---------- helpers for real results ---------- */
  const R = window.RESULTS || {};
  const METRICS = {
    risk: { label: "Rủi ro thực tế (%)", y: [0, 0.7], ticks: [0, 0.2, 0.4, 0.6], f: (v, t) => fmt(v, t ? 3 : 1) + "%", alphaRef: true },
    empirical: { label: "Mức giảm thực tế", y: [0, 100], ticks: [0, 25, 50, 75, 100], f: (v, t) => t ? pct(v) : v + "%", diag: true },
    ndcg: { label: "nDCG@20", y: [0, 0.7], ticks: [0, 0.2, 0.4, 0.6], f: (v, t) => fmt(v, t ? 3 : 1) },
    recall: { label: "Recall@20", y: [0, 0.7], ticks: [0, 0.2, 0.4, 0.6], f: (v, t) => fmt(v, t ? 3 : 1) },
    size: { label: "Số video |S|", y: [0, 20], ticks: [0, 5, 10, 15, 20], f: (v, t) => fmt(v, t ? 1 : 0) },
    replaced: { label: "Số video đã xem được đưa vào", y: [0, 20], ticks: [0, 5, 10, 15, 20], f: (v, t) => fmt(v, t ? 1 : 0) },
  };
  const metricOptions = (keys) => keys.map((k) => ({ v: k, label: METRICS[k].label }));
  function resultsChart(root, seriesDefs, metric, idx) {
    const M = METRICS[metric];
    const val = (p) => metric === "risk" ? p.risk * 100 : p[metric];
    const S = seriesDefs.map((d) => ({ name: d.name, color: d.color, points: d.data.points.map((p) => ({ x: p.desired, y: val(p) })) }));
    legend(root.querySelector(".legend"), S);
    const x = seriesDefs[0].data.points[idx].desired;
    lineChart(root.querySelector(".plot"), {
      series: S, xDomain: [0, 100], yDomain: M.y, xTicks: [0, 25, 50, 75, 100], yTicks: M.ticks,
      xFmt: (v, t) => t ? pct(v) : v + "%", yFmt: M.f, xLabel: "Mức giảm mong muốn (%)", yLabel: M.label, xName: "Mức giảm mong muốn",
      refLines: M.diag ? [{ points: [{ x: 0, y: 0 }, { x: 100, y: 100 }], label: "đường chéo" }]
        : M.alphaRef ? [{ points: seriesDefs[0].data.points.map((p) => ({ x: p.desired, y: p.alpha * 100 })), label: "α" }] : [],
      marker: x, dots: S.map((s) => ({ x, y: s.points[idx].y, color: s.color })), height: 250,
    });
    const rows = seriesDefs.map((d, i) => { const p = d.data.points[idx]; return `<tr><td><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:${d.color};margin-right:6px"></span>${d.name}</td>
      <td class="num">${fmt(p.risk * 100, 3)}%</td><td class="num">${fmt(p.alpha * 100, 3)}%</td><td class="num">${fmt(p.ndcg, 3)}</td><td class="num">${fmt(p.size, 1)}</td><td class="num">${fmt(p.replaced, 1)}</td>
      <td>${p.meanViolation ? '<span class="bad">vượt α ✗</span>' : '<span class="ok">≤ α ✓</span>'}</td></tr>`; }).join("");
    root.querySelector(".readout").innerHTML = `<table><tr><th>Cấu hình</th><th>Rủi ro</th><th>α</th><th>nDCG@20</th><th>|S|</th><th>Video đã xem</th><th>Trung bình 10 run</th></tr>${rows}</table>`;
  }
  function sliderOver(root, n, onChange) {
    const s = root.querySelector("input[name=desired]"); s.max = n - 1; s.value = Math.round((n - 1) / 2);
    s.addEventListener("input", () => onChange(+s.value));
    return s;
  }

  /* ---------- Demo 3: real results, Remove vs Replace per scorer ---------- */
  function demoResults() {
    const root = document.getElementById("demo-results"); if (!root || !R["01_results_remove_replace"]) return;
    const D = R["01_results_remove_replace"];
    let model = "lightgcl", metric = "ndcg";
    const out = root.querySelector("output[name=desired]");
    const s = sliderOver(root, D["hybrid|lightgcl|beta=0.0|all"].points.length, () => draw());
    segmented(root.querySelector(".model"), ["lightgcl", "gformer", "siren", "sigformer"].map((m) => ({ v: m, label: { lightgcl: "LightGCL", gformer: "GFormer", siren: "SiReN", sigformer: "SIGFormer" }[m] })), model, (v) => { model = v; draw(); });
    segmented(root.querySelector(".metric"), metricOptions(["ndcg", "empirical", "size", "recall"]), metric, (v) => { metric = v; draw(); });
    function draw() {
      const defs = [
        { name: "Remove", color: css("--series-1"), data: D[`remove|${model}|beta=0.0|all`] },
        { name: "Replace", color: css("--series-2"), data: D[`hybrid|${model}|beta=0.0|all`] },
      ];
      out.value = pct(defs[0].data.points[+s.value].desired, 0);
      resultsChart(root, defs, metric, +s.value);
    }
    draw();
  }

  /* ---------- Demo 4: beta ablation ---------- */
  function demoBeta() {
    const root = document.getElementById("demo-beta"); if (!root || !R["02_ablation_beta"]) return;
    const D = R["02_ablation_beta"];
    let metric = "empirical";
    const out = root.querySelector("output[name=desired]");
    const s = sliderOver(root, D["hybrid|lightgcl|beta=0.0|all"].points.length, () => draw());
    segmented(root.querySelector(".metric"), metricOptions(["empirical", "ndcg", "size", "replaced"]), metric, (v) => { metric = v; draw(); });
    function draw() {
      const defs = [
        { name: "Không lọc", color: css("--series-1"), data: D["hybrid|lightgcl|beta=-1.0|all"] },
        { name: "W% > 0%", color: css("--series-2"), data: D["hybrid|lightgcl|beta=0.0|all"] },
        { name: "W% > 50%", color: css("--series-3"), data: D["hybrid|lightgcl|beta=0.5|all"] },
        { name: "W% > 100%", color: css("--series-4"), data: D["hybrid|lightgcl|beta=1.0|all"] },
      ].filter((d) => d.data);
      out.value = pct(defs[0].data.points[+s.value].desired, 0);
      resultsChart(root, defs, metric, +s.value);
    }
    draw();
  }

  /* ---------- Demo 5: low- vs high-reporting users ---------- */
  function demoUsers() {
    const root = document.getElementById("demo-users"); if (!root || !R["03_results_hard_easy_users"]) return;
    const D = R["03_results_hard_easy_users"];
    let metric = "risk";
    const out = root.querySelector("output[name=desired]");
    const s = sliderOver(root, D["hybrid|lightgcl|beta=0.0|easy"].points.length, () => draw());
    segmented(root.querySelector(".metric"), metricOptions(["risk", "ndcg", "size"]), metric, (v) => { metric = v; draw(); });
    function draw() {
      const defs = [
        { name: "Replace · ít báo cáo", color: css("--series-1"), data: D["hybrid|lightgcl|beta=0.0|easy"] },
        { name: "Replace · hay báo cáo", color: css("--series-2"), data: D["hybrid|lightgcl|beta=0.0|hard"] },
        { name: "Remove · ít báo cáo", color: css("--series-3"), data: D["remove|lightgcl|beta=0.0|easy"] },
        { name: "Remove · hay báo cáo", color: css("--series-4"), data: D["remove|lightgcl|beta=0.0|hard"] },
      ];
      out.value = pct(defs[0].data.points[+s.value].desired, 0);
      resultsChart(root, defs, metric, +s.value);
    }
    draw();
  }

  /* ---------- Table: guarantee check ---------- */
  function guaranteeTable() {
    const t = document.getElementById("guarantee-table"); if (!t || !R["01_results_remove_replace"]) return;
    const D = R["01_results_remove_replace"];
    const names = { lightgcl: "LightGCL", gformer: "GFormer", siren: "SiReN", sigformer: "SIGFormer" };
    let rows = "";
    for (const strat of ["remove", "hybrid"]) for (const m of ["lightgcl", "gformer", "siren", "sigformer"]) {
      const d = D[`${strat}|${m}|beta=0.0|all`]; if (!d) continue;
      const perRun = d.points.reduce((a, p) => a + p.violRuns, 0), total = d.points.length * d.runs;
      const mean = d.points.filter((p) => p.meanViolation).length;
      const pos = d.points.filter((p) => p.alpha > 0);
      const worst = pos.length ? Math.max(...pos.map((p) => (p.risk - p.alpha) / p.alpha * 100)) : 0;
      const onlyZero = mean > 0 && worst <= 0;
      rows += `<tr><td>${strat === "hybrid" ? "Replace" : "Remove"}</td><td>${names[m]}</td><td class="num">${perRun}/${total}</td>
        <td class="num">${mean ? `<span class="bad">${mean}/${d.points.length}</span>` : `<span class="ok">0/${d.points.length}</span>`}</td>
        <td class="num">${worst > 0 ? "+" + fmt(worst, 1) + "%" : onlyZero ? "chỉ tại α = 0" : "–"}</td></tr>`;
    }
    t.innerHTML = `<tr><th>Chiến lược</th><th>Mô hình</th><th>Vượt α (từng run)</th><th>Vượt α (trung bình 10 run)</th><th>Vượt nhiều nhất (so với α)</th></tr>` + rows;
  }

  window.initDemos = function () { demoLambda(); demoCalib(); demoResults(); demoBeta(); demoUsers(); guaranteeTable(); };
})();
