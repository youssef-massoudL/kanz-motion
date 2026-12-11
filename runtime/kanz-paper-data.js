/* Data graphs for the paper kit (2026-12-11, after Youssef's note on the money race: «it's better to have with a graph and data visualization»).
 *
 *   const r = P.race(scene, { years: [2013, ...], series: [{ key, name, icon, color, values }], t0: 2.8, t1: 9, fact: "race" });
 *   r.punch("gold", 9.2)   the label jumps once: the answer
 *
 * One line per place, drawn left to right over the years. The object rides the head of its line with its name and its value counting beside it.
 * Values between two years are drawn as a straight line. The scale grows with the biggest value (grid lines say how much); every line shares it.
 * Everything stays in the safe zone: graph x 120-668, y 460-1225, labels up to x 1015 (960 low down), the year top left, years under the base line; y 1290-1430 stays free for the subtitle.
 */
(function () {
  const K = window.K, make = K.paper;
  K.paper = (o) => {
    const P = make(o), tl = P.tl;
    P.race = (par, v) => {
      const Y = v.years, n = Y.length - 1, x0 = v.x0 || 120, x1 = v.x1 || 668, top = v.top || 462, base = v.base || 1225, gap = v.gap || 150, NS = "http://www.w3.org/2000/svg";
      const colors = P.dark ? ["#d5adef", "#a765d6", "#8d7d9b"] : ["#6a25a0", "#a765d6", "#8d7d9b"], paper = P.dark ? "#1b1224" : "#fffdf8", ink = P.dark ? "#fff" : "#1c0b29";
      const box = P.el("", par, { left: 0, top: 0 }), svg = document.createElementNS(NS, "svg");
      svg.setAttribute("width", 1080); svg.setAttribute("height", 1920); svg.style.cssText = "left:0;top:0;overflow:visible";
      const mk = (tag, at, p = svg) => { const e = document.createElementNS(NS, tag); Object.entries(at).forEach(([k, x]) => e.setAttribute(k, x)); p.appendChild(e); return e; };
      const u = (t) => Math.max(0, Math.min(1, (t - v.t0) / (v.t1 - v.t0))) * n, X = (q) => x0 + (x1 - x0) * q / n;
      const val = (s, q) => { const i = Math.min(n - 1, Math.floor(q)); return s.values[i] + (s.values[i + 1] - s.values[i]) * (q - i); };
      const peak = Y.map((_, i) => Math.max(...v.series.map((s) => Math.max(...s.values.slice(0, i + 1))))), high = (q) => { const i = Math.min(n - 1, Math.floor(q)); return Math.max(v.min || 46000, 1.08 * Math.max(peak[i], ...v.series.map((s) => val(s, q)))); };
      // the scale: round numbers come down as the biggest value grows; the fine ones leave when they would crowd
      const grid = (v.grid || [20000, 50000, 100000, 150000, 200000, 250000]).map((g) => { const l = P.el("prgrid", box, { left: x0 - 20 + "px", width: 1015 - x0 + 20 + "px", top: 0 }), b = P.el("prnum", box, { left: "120px", top: 0 }, v.label ? v.label(g) : `${(g / 1000).toLocaleString("en-US")} ألف`); return { g, l, b }; });
      box.appendChild(svg);
      const year = P.text(box, String(Y[0]), { x: v.yearX || 235, y: v.yearY || 342, size: v.yearSize || 150, cls: "pu", fact: v.fact });
      (v.ticks || [0, Math.round(n / 3), Math.round(2 * n / 3), n]).forEach((i) => P.text(box, `<bdi>${Y[i]}</bdi>`, { x: Math.max(X(i), 160), y: base + 34, size: 38, cls: "small", fact: v.fact }));
      const run = v.series.map((s, i) => {
        const c = s.color || colors[i], w = i ? 18 : 25, sh = mk("polyline", { fill: "none", stroke: P.dark ? "rgba(0,0,0,.6)" : "rgba(28,11,41,.28)", "stroke-width": w, "stroke-linejoin": "round", "stroke-linecap": "round", transform: "translate(6 9)" }), rim = mk("polyline", { fill: "none", stroke: paper, "stroke-width": w + 14, "stroke-linejoin": "round", "stroke-linecap": "round" }), line = mk("polyline", { fill: "none", stroke: c, "stroke-width": w, "stroke-linejoin": "round", "stroke-linecap": "round" });
        const h = P.el("", box, { left: 0, top: 0 }), pop = P.el("", h, { left: 0, top: 0 }); P.img(s.icon, pop, { w: s.w || 120 });
        const num = P.text(pop, s.values[n].toLocaleString("en-US"), { y: 28, size: i ? 68 : 76, fact: v.fact }), name = P.text(pop, s.name, { y: i ? -44 : -48, size: 46, cls: "small" });
        [num, name].forEach((e) => { gsap.set(e, { xPercent: 0, x: 72 }); }); num.style.color = i ? "" : (P.dark ? "#d5adef" : c); num.style.direction = "ltr";
        return { s, lines: [sh, rim, line], h, pop, num };
      });
      run.slice().reverse().forEach((r) => r.lines.forEach((l) => svg.appendChild(l)));             // the first series is drawn last, on top
      const prev = K.seek;
      K.seek = (t) => {
        const p = prev(t), q = u(t), m = high(q), Yv = (x) => base - (base - top) * x / m;
        grid.forEach(({ g, l, b }) => { const y = Yv(g), a = Math.max(0, Math.min(1, (y - top + 10) / 40)) * (g < 50000 ? Math.max(0, Math.min(1, (80000 - m) / 25000)) : g % 100000 ? Math.max(0, Math.min(1, (330000 - m) / 25000)) : 1); l.style.top = y + "px"; b.style.top = y - 46 + "px"; l.style.opacity = a; b.dataset.a = a; b.dataset.y = y; });
        const at = run.map((r) => { const pts = []; for (let i = 0; i <= Math.floor(q); i++) pts.push([X(i), Yv(r.s.values[i])]); const x = val(r.s, q), y = Yv(x); pts.push([X(q), y]); const str = pts.map((z) => z.map((k) => k.toFixed(1)).join(",")).join(" "); r.lines.forEach((l) => l.setAttribute("points", str));
          r.num.textContent = (t >= v.t1 ? r.s.values[n] : Math.round(x / 100) * 100).toLocaleString("en-US"); return { r, y }; });
        const o = at.sort((a, b) => a.y - b.y || run.indexOf(a.r) - run.indexOf(b.r)); let low = base - 66;         // biggest on top; keep the labels apart, the lowest one above the base line
        for (let i = o.length - 1; i >= 0; i--) { o[i].p = Math.min(o[i].y, low); low = o[i].p - gap; }
        o.forEach((a) => { a.r.h.style.transform = `translate(${X(q)}px,${a.p}px)`; });
        // a scale label leaves while a line or a riding object is on its place, so it is never read through one
        grid.forEach(({ b }) => { const y = +b.dataset.y, hit = run.some((r) => { for (let i = 0; i <= 12; i++) { const z = Math.min(q, (i / 12) * (250 - x0) / (x1 - x0) * n); const k = Yv(val(r.s, z)); if (k > y - 66 && k < y + 14) return true; } return false; }) || (X(q) < 330 && o.some((z) => Math.abs(z.p - (y - 26)) < 80)); b.style.opacity = hit ? 0 : b.dataset.a; });
        year.textContent = t >= v.t1 ? Y[n] : Y[Math.floor(q + 1e-6)]; return p;
      };
      return { year, base, punch: (key, t, k = 1.16) => { const r = run.find((z) => z.s.key === key); tl.to(r.pop, { keyframes: [{ scale: k, duration: 0.12, ease: "power2.out" }, { scale: 1, duration: 0.3, ease: "back.out(2)" }], transformOrigin: "0 0" }, t); },
        when: (key, x) => { const s = v.series.find((z) => z.key === key); for (let t = v.t0; t <= v.t1; t += 0.02) if (val(s, u(t)) >= x) return t; return v.t1; } };
    };
    return P;
  };
})();
