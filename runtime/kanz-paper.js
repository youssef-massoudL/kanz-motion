/* Kanz paper kit (2026-12-11): the cut-paper style Youssef approved on light-test-01 («I like this so much, even if I do it dark mode I still want
 * the same style»), as parts any reel can use. Guide: docs/PAPER-KIT.md. Art: engine/paper_art.py -> library/paper/.
 *
 *   const P = K.paper({ n: 834, layout: [["face", 0, 5.5], ["split", 5.5, 7.4], ["alone", 7.4, 10.3], ["face", 10.3, END]] });
 *
 * K.paper calls K.footage / K.split itself from the layout, draws the board above them, and owns the torn edge and the captions on board moments.
 * Everything that can be changed from outside the scene comes from window.KCARD (build/card.js, written by engine/card.py from video.json):
 *   P.field(key, default, { label, kind, at })   returns card.edit[key] when it is set; every field is listed in P.report().fields
 * Boards never repeat by accident: P.report() lists the moves and objects used, engine/card.py compares them with the last videos (variety check).
 * Numbers: text with digits needs { fact: "id" } (a checked row in video.json), { said: true } (he says it) or { example: true } («مثال» is on the board).
 */
(function () {
  const K = window.K, A = window.KPAPER_ASSETS || {}, CARD = window.KCARD || {}, EDIT = CARD.edit || {};
  const lerp = (a, b, u) => a + (b - a) * u;

  K.paper = function (o) {
    const tl = K.tl, stage = document.getElementById("stage"), before = document.getElementById("headline"), END = o.end || window.DURATION;
    const dark = (CARD.theme || o.theme || "light") === "dark";
    stage.classList.add("paper"); if (dark) stage.classList.add("paper-dark");
    const base = o.base || "../../library/paper/";
    const rep = { theme: dark ? "dark" : "light", series: CARD.series || "", layout: o.layout, fields: [], moves: [], objects: {}, numbers: [], marks: [] };
    const wins = (m) => o.layout.filter((l) => l[0] === m).map(([, a, b, z]) => (z ? [a, b, z] : [a, b]));
    const LOOK = CARD.look || null, faces = o.layout.some((l) => l[0] !== "alone");                 // the series of this video (library/series.json)
    if (LOOK) stage.style.setProperty("--key", LOOK.accent);
    if (LOOK && LOOK.page) stage.classList.add("pg-" + LOOK.page);                                  // clean = flat lilac (the app), page = white page with a black edge
    if (faces) K.footage({ dir: o.face || "assets/face", n: o.n, xstyle: "cut", end: END, windows: wins("face") }); else K.duration = END;
    if (wins("split").length) K.split({ dir: o.half || "assets/half", n: o.n, windows: wins("split") });

    const PB = document.createElement("div"); PB.id = "PB"; stage.insertBefore(PB, before);
    const torn = document.createElement("div"); torn.id = "ptorn"; stage.insertBefore(torn, before);
    const follow = [], boards = [];
    o.layout.forEach(([m, a, b]) => { if (m === "face") return; const l = boards[boards.length - 1]; if (l && Math.abs(l[1] - a) < 0.02) l[1] = b; else boards.push([a, b]); });

    const P = { tl, dark, END, boards, report: () => rep, FLOOR: { split: 884, alone: 1290 }, SAFE: { top: 270, bottom: 1440 } };
    const CAPY = o.capY || 1426;                                             // subtitles END here: above the platform's own text (y 1440), one height for the whole video
    const PTS = CARD.face && CARD.face.points, EVERY = (CARD.face && CARD.face.every) || 6;      // his exact eyes, mouth and chin (engine/face_points.py)
    let seed = o.seed || [...String(CARD.id || location.pathname.split("/").slice(-2)[0])].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 2147483646, 7) + 1;
    P.rnd = (a = -1, b = 1) => { seed = (seed * 16807) % 2147483647; return a + (b - a) * seed / 2147483647; };

    // ---------- fields: what the page can change without touching the scene ----------
    P.field = (key, def, f = {}) => {
      const v = key in EDIT ? EDIT[key] : def;
      rep.fields.push({ key, label: f.label || key, kind: f.kind || (typeof def === "number" ? "number" : "text"), def, value: v, at: f.at ?? null });
      return v;
    };

    // ---------- elements ----------
    const el = (cls, par, css = {}, html) => { const e = document.createElement("div"); e.className = cls; Object.assign(e.style, css); if (html != null) e.innerHTML = String(html).replace(/٪/g, '<span class="pct">٪</span>'); (par || PB).appendChild(e); return e; };
    P.el = el;
    const mid = (e, v) => { gsap.set(e, { xPercent: -50, yPercent: -50, left: 0, top: 0, ...v }); return e; };
    const url = (name) => { const n = dark && A[name + "-d"] ? name + "-d" : name; if (!A[n]) throw new Error(`K.paper: no art "${name}". Run: python engine/paper_art.py ${name}`); return base + n + ".png"; };
    P.show = (e, t) => { tl.set(e, { autoAlpha: 0 }, 0); tl.set(e, { autoAlpha: 1 }, t); return e; };
    P.hide = (e, t) => { tl.set(e, { autoAlpha: 0 }, t); return e; };
    P.from = (e, t, a, b = {}, d = 0.3, ease = "back.out(1.8)") => { P.show(e, t); tl.fromTo(e, a, { ...b, duration: d, ease, immediateRender: false }, t); return e; };

    // a group of things that live from t0 to t1; put every board idea in its own scene
    P.scene = (t0, t1, par) => { const s = el("", par, { left: 0, top: 0 }); tl.set(s, { autoAlpha: 0 }, 0); tl.set(s, { autoAlpha: 1 }, t0); tl.set(s, { autoAlpha: 0 }, t1); return s; };
    // a holder whose place depends on the layout: split {x,y,s} <-> alone {x,y,s}; children sit at its 0,0. until: after it, stay in that mode
    P.place = (par, split, alone, lock) => {
      const h = el("", par, { left: 0, top: 0 });
      follow.push((u, t) => { if (lock && t > lock[0]) u = lock[1] === "split" ? 1 : 0; h.style.transform = `translate(${lerp(alone[0], split[0], u)}px,${lerp(alone[1], split[1], u)}px) scale(${lerp(alone[2] ?? 1, split[2] ?? 1, u)})`; });
      return h;
    };
    P.img = (name, par, v = {}) => {
      const i = document.createElement("img"), w = v.w || 400; i.src = url(name); i.className = v.shadow === "none" ? "" : v.shadow || "hard";
      const key = name in A ? name : name + "-d"; i.style.cssText = `left:0;top:0;width:${w}px`; i.dataset.h = w * A[key][1] / A[key][0]; par.appendChild(i);
      gsap.set(i, { xPercent: -50, yPercent: v.foot ? -100 : -50, x: v.x || 0, y: v.y || 0, rotation: v.rot || 0, transformOrigin: v.foot ? "50% 100%" : "50% 50%" });
      const k = name.replace(/-(r|flat|\d)$/g, "").replace(/\d?(-r)?$/, ""); rep.objects[k] = (rep.objects[k] || 0) + 1;
      return i;
    };
    const checkNumber = (html, v) => {
      const raw = String(html).replace(/<[^>]*>/g, ""); if (!/\d/.test(raw)) return;
      rep.numbers.push({ text: raw.trim(), fact: v.fact || null, said: !!v.said, example: !!v.example, at: v.at ?? null });
    };
    P.text = (par, html, v = {}) => {
      checkNumber(html, v);
      const e = mid(el("pt " + (v.cls || ""), par, { fontSize: (v.size || 96) + "px" }, html), { x: v.x || 0, y: v.y || 0, rotation: v.rot || 0 });
      if (v.at != null) P.from(e, v.at, v.enter || { scale: 0.5 }, { scale: 1, ...(v.enter && "x" in v.enter ? { x: v.x || 0 } : {}), ...(v.enter && "y" in v.enter ? { y: v.y || 0 } : {}), rotation: v.rot || 0 }, v.dur || 0.28, v.ease);
      if (v.out != null) P.hide(e, v.out);
      return e;
    };
    P.tag = (par, html, v = {}) => {                        // a torn strip with a short label: kind "" white, "p" purple, "r" red
      checkNumber(html, v);
      const size = v.size || 56, w = v.w || Math.max(220, html.replace(/<[^>]*>/g, "").length * size * 0.5 + 110);
      const e = mid(el("ptag " + (v.kind || ""), par, { width: w + "px", height: size * 1.9 + "px", fontSize: size + "px", backgroundImage: `url(${base}strip${v.kind ? "-" + v.kind : ""}.png)` }, html), { x: v.x || 0, y: v.y || 0, rotation: v.rot || 0 });
      if (v.at != null) P.from(e, v.at, { scale: 0.5, rotation: (v.rot || 0) - 8 }, { scale: 1, rotation: v.rot || 0 }, 0.26, "back.out(2)");
      if (v.out != null) P.hide(e, v.out);
      return e;
    };
    // the title on torn strips, complete from frame 0 (EDIT-2). lines: strings, *word* = purple, !word! = red
    // a video with a series gets that series' title (K.paper reads it from the card), the same call in the scene
    P.title = (lines, v = {}) => {
      if (LOOK && LOOK.title !== "strips") return seriesTitle(lines, v);
      const y = Math.max(284, v.y || 0), size = v.size || 92, until = v.until || 2.96;
      lines = P.field("title", lines.join("\n"), { label: "Title", kind: "lines", at: 0 }).split("\n").slice(0, 3);
      const t = document.createElement("div"); t.id = "ptitle"; t.style.top = y + "px"; stage.appendChild(t);
      lines.forEach((l, i) => {
        const d = document.createElement("div"), plain = l.replace(/[*!]/g, ""); d.style.cssText = `top:${i * size * 1.39}px;font-size:${size}px;height:${size * 1.58}px;background-image:url(${base}strip-long.png)`;
        const s = document.createElement("span"); d.appendChild(s);
        l.split(/(\*[^*]+\*|![^!]+!)/).forEach((p) => { const b = document.createElement("b"); b.style.fontWeight = 700; b.textContent = p.replace(/^[*!]|[*!]$/g, ""); if (/^\*/.test(p)) b.className = "pu"; if (/^!/.test(p)) b.className = "loss"; s.appendChild(b); });
        s.style.whiteSpace = "pre"; t.appendChild(d);
        const fit = () => { s.style.fontSize = ""; let w = s.offsetWidth; const z = Math.min(1, 900 / w); if (z < 1) { s.style.fontSize = size * z + "px"; w = 900; } d.style.width = w + 96 + "px"; d.style.marginLeft = -(w + 96) / 2 + "px"; };
        fit(); if (document.fonts) document.fonts.ready.then(fit);
        rep.title = (rep.title ? rep.title + " " : "") + plain;
      });
      { const f = faceRoom(until); if (f) P.lower(Math.max(0, Math.min(190, 1300 - f[1], y + lines.length * size * 1.39 + 34 - f[0]))); }
      gsap.set(t, { autoAlpha: 1, scale: 1.07, rotation: -3 }); tl.to(t, { scale: 1, duration: 0.3, ease: "power3.out" }, 0); tl.set(t, { autoAlpha: 0 }, until);
      K.captionsFrom = Math.max(K.captionsFrom || 0, until); P.mark(0.5, "Title");
      return t;
    };

    // ---------- series titles: one look per series, sized to the words, kept off his eyes and mouth ----------
    const paint = (box, l, size) => {                                        // *word* = the series colour, !word! = red
      const d = document.createElement("div"); d.className = "ln"; d.style.fontSize = size + "px";
      l.split(/(\*[^*]+\*|![^!]+!)/).forEach((p) => { if (!p) return; const b = document.createElement("b"); b.textContent = p.replace(/^[*!]|[*!]$/g, ""); if (/^\*/.test(p)) b.className = "ac"; if (/^!/.test(p)) b.className = "loss"; d.appendChild(b); });
      box.appendChild(d); return d;
    };
    function seriesTitle(lines, v) {
      const S = LOOK, kind = o.layout[0][0] === "face" && /^(app|word)$/.test(S.title) ? "torn" : S.title, x = {}, until = v.until || S.until || 2.96, faceEnd = (o.layout.find((l) => l[0] === "face") || [0, 0, END])[2];
      lines = P.field("title", lines.join("\n"), { label: "Title", kind: "lines", at: 0 }).split("\n").filter((l) => l.trim()).slice(0, 3);
      (S.extra || []).forEach((f) => { x[f.key] = P.field(f.key, v[f.key] ?? f.def, { label: f.label, at: f.at }); if (f.need && !String(x[f.key]).trim()) (rep.missing = rep.missing || []).push(f.label); });
      if (kind === "app" || kind === "word") return plainTitle(kind, lines, v, x);
      const n = lines.length, t = document.createElement("div"); t.id = "ptitle"; t.className = "ser k-" + kind; stage.appendChild(t);
      t.style.setProperty("--ac", S.accent); t.style.setProperty("--tk", S.ink);
      const mk = (cls, par = t) => { const d = document.createElement("div"); d.className = cls; par.appendChild(d); return d; };
      const tag = S.tag ? mk("stag") : null; if (tag) { tag.textContent = S.tag; tag.style.backgroundImage = `url(${base}tag-${S.strip}.png)`; }
      const card = mk("scard"), body = mk("sbody", card); let top = null, stamp = null;
      if (kind === "torn") body.style.backgroundImage = `url(${base}sheet${n}-${S.sheet}.png)`;
      if (kind === "calendar") { top = mk("scal", body); top.innerHTML = "<i></i><i></i>"; const b = document.createElement("span"); b.textContent = x.date; top.appendChild(b); }
      if (kind === "note") { top = mk("swho", body); top.textContent = x.who; }
      const L = lines.map((l) => paint(body, l, 100)), k0 = kind === "note" ? 1 : S.size || 1;   // size in series.json: the whole card smaller
      if (x.stamp) { stamp = mk("sstamp"); const b = mk("sst", stamp); b.textContent = x.stamp; }
      const fit = () => {
        const max = { 1: 146, 2: 130, 3: 102 }[n] * (v.k || 1), w = Math.max(...L.map((d) => { d.style.fontSize = "100px"; return d.offsetWidth; })) || 1;
        let size = Math.min(max, 100 * (kind === "note" ? 792 : kind === "ticket" ? 850 : 880) / w), z = 1;
        const lay = () => {
          const s = size * z, lh = 1.24, pad = { torn: [52, 60], calendar: [146, 62], note: [100, 46], ticket: [44, 60] }[kind] || [40, 50], h = n * s * lh + pad[0] * z + pad[1] * z, y0 = tag ? (top ? 106 : 96) : 0;
          L.forEach((d, i) => { d.style.fontSize = s + "px"; d.style.lineHeight = s * lh + "px"; d.style.top = pad[0] * z + i * s * lh + "px"; });
          card.style.top = y0 + "px"; body.style.height = h + "px";
          if (stamp) stamp.style.top = y0 + h - 22 + "px";
          return (y0 + h) * k0;
        };
        const z1 = k0 < 1 ? 0.72 : 1; z = z1; let H = lay(), y = P.SAFE.top - (tag ? (k0 < 1 ? 35 : 34) : 0); const f = faceRoom(until); // the card is at the top, its words inside the safe zone (Youssef, 11 Dec 2026)
        if (f) {                                                               // and above his eyebrows: a smaller title first, then his picture sits lower in this first shot
          const most = Math.max(0, Math.min(190, 1300 - f[1])), need = () => y + H + 8 - f[0];
          for (z = z1, H = lay(); need() > Math.min(most, 110) && z > 0.84; z -= 0.02) H = lay();
          for (; need() > most && z > 0.68; z -= 0.02) H = lay();
          P.lower(Math.max(0, Math.min(most, need())));
        }
        if (v.y != null) y = v.y;
        t.style.top = y + "px"; t.style.height = H + "px"; rep.titleBox = [60, Math.round(y), 1020, Math.round(y + H)]; rep.lowered = Math.round(low); rep.titleSize = Math.round(size * z);
      };
      fit(); if (document.fonts) document.fonts.ready.then(fit);
      rep.title = lines.join(" ").replace(/[*!]/g, "");
      gsap.set(t, { autoAlpha: 1, scale: k0, transformOrigin: "50% 0" });
      if (kind === "calendar") tl.fromTo(card, { rotationX: -62, transformPerspective: 1800, transformOrigin: "50% 0" }, { rotationX: 0, duration: 0.24, ease: "power2.out" }, 0);
      else tl.fromTo(card, { scale: 1.16, transformOrigin: "50% 50%" }, { scale: 1, duration: 0.17, ease: "power2.out" }, 0);
      if (stamp) { tl.set(stamp, { autoAlpha: 0 }, 0); tl.fromTo(stamp, { autoAlpha: 1, scale: 2.4 }, { autoAlpha: 1, scale: 1, duration: 0.12, ease: "power2.in", immediateRender: false }, 0.72);
        tl.to(t, { keyframes: [{ x: 9, y: -7 }, { x: -7, y: 6 }, { x: 4, y: -3 }, { x: 0, y: 0 }], duration: 0.22, ease: "none" }, 0.84); P.mark(1.4, "The stamp"); }
      (S.sounds || []).forEach(([s, at, g]) => K.sfx(at, s, g));
      if (kind === "note") {                                                   // big while it is read, then small above him until his first face window ends
        const to = Math.min(v.small || 7, faceEnd); tl.to(t, { scale: 0.58, duration: 0.3, ease: "power3.inOut" }, until - 0.3); if (top) tl.to(top, { autoAlpha: 0, duration: 0.2 }, until - 0.3); tl.set(t, { autoAlpha: 0 }, to); P.mark(until + 0.4, "The note is small");
      } else tl.set(t, { autoAlpha: 0 }, until);
      K.captionsFrom = Math.max(K.captionsFrom || 0, until); P.mark(0.5, "Title");
      return t;
    }
    // the app: tag and title above the phone. the dictionary: the word stays on the page as its headline
    function plainTitle(kind, lines, v, x) {
      const app = kind === "app", until = v.until || (app ? 2.6 : END), small = app ? null : v.small || 2, t = document.createElement("div"); t.id = "ptitle"; t.className = "ser k-" + kind; stage.appendChild(t);
      const mk = (cls) => { const d = document.createElement("div"); d.className = cls; t.appendChild(d); return d; };
      const tag = mk("stag"); tag.textContent = LOOK.tag; tag.style.backgroundImage = `url(${base}tag-${LOOK.strip}.png)`; t.style.setProperty("--ac", dark ? "#d5adef" : LOOK.accent); t.style.setProperty("--tk", dark ? "#fff" : LOOK.ink);
      const body = mk("sbody"), L = lines.map((l) => paint(body, l, 100)); let ask = null;
      if (!app) { ask = mk("sask"); ask.textContent = x.ask; } const ask0 = ask;
      const fit = () => { const w = Math.max(...L.map((d) => { d.style.fontSize = "100px"; return d.offsetWidth; })) || 1, s = Math.min(app ? { 1: 150, 2: 104, 3: 72 }[lines.length] : { 1: 230, 2: 160, 3: 120 }[lines.length], 100 * (app ? 940 : 850) / w);
        L.forEach((d, i) => { d.style.fontSize = s + "px"; d.style.lineHeight = s * 1.2 + "px"; d.style.top = i * s * 1.2 + "px"; }); if (ask0) ask0.style.top = 410 + lines.length * s * 1.2 + 34 + "px"; rep.titleSize = Math.round(s); };
      fit(); if (document.fonts) document.fonts.ready.then(fit);
      rep.title = lines.join(" ").replace(/[*!]/g, ""); gsap.set(t, { autoAlpha: 1 });
      tl.fromTo(body, { scale: 1.1, transformOrigin: app ? "50% 50%" : "100% 50%" }, { scale: 1, duration: 0.17, ease: "power2.out" }, 0);
      if (ask) { tl.fromTo(ask, { clipPath: "inset(-20px 0 -20px 100%)" }, { clipPath: "inset(-20px 0 -20px 0%)", duration: 0.4, ease: "power2.inOut" }, 0.3); }
      (LOOK.sounds || []).forEach(([s, at, g]) => K.sfx(at, s, g)); tl.set(t, { autoAlpha: 0 }, until); P.mark(0.9, "Title");
      if (app) { K.captionsFrom = Math.max(K.captionsFrom || 0, until); return t; }
      // dictionary: after the intro the word rolls away and what he says takes its place, large. Every next line rolls into the same spot,
      // so the text that moves is the biggest thing on the page: the subtitles are shown here and never under the graphic
      K.captionsFrom = 1e9; P.sfx(small, "paper", 0.25);
      const rows = [], head = mk("shead"), rule = mk("srule"); head.textContent = lines.join(" ").replace(/[*!]/g, "");
      tl.to(tag, { y: -2, scale: 0.62, transformOrigin: "100% 0%", duration: 0.3, ease: "power3.inOut" }, small); P.show(head, small + 0.2); P.show(rule, small + 0.2);
      tl.to(ask, { autoAlpha: 0, duration: 0.08 }, small); tl.to(body, { yPercent: -60, scaleY: 0.2, autoAlpha: 0, transformOrigin: "50% 0%", duration: 0.2, ease: "power2.in" }, small);
      P.ask = (text, at) => {
        text = P.field("say" + at, text, { label: "Large text", kind: "lines", at }); const d = mk("smean"), many = text.includes("\n"), inner = document.createElement("div"); inner.className = "roll"; d.appendChild(inner);
        const draw = () => {                                                   // one line, or two lines of about the same length
          const put = (ls) => { inner.innerHTML = ""; return ls.map((l) => paint(inner, l, 100)); }, W = (ds) => Math.max(...ds.map((e) => e.offsetWidth)); let ls = many ? text.split("\n").slice(0, 3) : [text], ds = put(ls);
          if (!many && W(ds) > 700) { const ws = text.match(/\*[^*]+\*\S*|\S+/g); let best = 1e9; for (let i = 1; i < ws.length; i++) { const c = [ws.slice(0, i).join(" "), ws.slice(i).join(" ")], w = W(put(c)); if (w < best) { best = w; ls = c; } } ds = put(ls); }
          const z = Math.min(ls.length > 1 ? 136 : 164, 100 * 880 / W(ds)); ds.forEach((e) => { e.style.fontSize = z + "px"; e.innerHTML = e.innerHTML.replace(/٪/g, '<span class="pct">٪</span>'); }); rep.saySize = Math.min(rep.saySize || 999, Math.round(z)); };
        draw(); if (document.fonts) document.fonts.ready.then(draw);
        rows.push({ d, at }); rows.sort((m, k) => m.at - k.at); P.show(d, at); tl.fromTo(inner, { yPercent: 70, scaleY: 0.3, transformOrigin: "50% 100%" }, { yPercent: 0, scaleY: 1, duration: 0.24, ease: "back.out(1.4)", immediateRender: false }, at); return d;
      };
      (window.CAPTIONS || []).filter((c) => c.start >= small - 0.05).forEach((c) => P.ask(c.words.map((w) => (w.key ? `*${w.w}*` : w.w)).join(" ").replace(/\* \*/g, " "), Math.max(c.start, small + 0.16)));
      const was = K.seek; K.seek = (tt) => { const r = was(tt); const now = rows.filter((m) => tt >= m.at).pop(); rows.forEach((m) => { m.d.style.display = m === now ? "flex" : "none"; }); return r; };
      return t;
    }
    // P.app: the real app in a phone, full screen, centred and still. steps: [{ at, title, sub, rec: [a, b], tap: [x, y] | row: [x, y, w, h], zoom: "none" | "ring" | "magnifier" }]
    // rec = seconds of the recording played from `at` (then it holds on its last frame); tap / row are in recording pixels (720 wide).
    // zoom is a choice on the page, one per step (default: none), and so is the phone size. Small sits whole in the safe zone (y 270-1440);
    // in medium and large the bottom of the phone goes under the platform's own text, so a target down there needs the magnifier
    P.app = (v) => {
      const size = P.field("phone", v.size || "large", { label: "Phone size", kind: "choice", at: 0 }); rep.fields[rep.fields.length - 1].options = ["small", "medium", "large"];
      const W = v.w || { small: 424, medium: 480, large: 540 }[size] || 540, k = W / 720, HH = (v.h || 1558) * k, X = 540 - W / 2, Y = v.y || 502, n = v.steps.length, dir = v.dir || "assets/app/", sc = P.scene(0, END), ph = el("pphone", sc, { left: X - 14 + "px", top: Y - 14 + "px", width: W + 28 + "px", height: HH + 28 + "px", borderRadius: 62 * k + 14 + "px" });
      const cv = document.createElement("canvas"); cv.width = 720; cv.height = v.h || 1558; cv.style.cssText = `left:14px;top:14px;width:${W}px;height:${HH}px;border-radius:${62 * k}px`; ph.appendChild(cv);
      if (v.steps[0].at > 0) { gsap.set(ph, { y: 186 }); tl.to(ph, { y: 0, duration: 0.25, ease: "power3.out" }, v.steps[0].at); }      // lower while the title is up, then still
      const first = v.first ?? 0, segs = [{ at: 0, rec: [first, first] }, ...v.steps], g = cv.getContext("2d"), cache = new Map();
      const frameAt = (t) => { const s = segs.filter((q) => t >= q.at).pop(); return Math.round(Math.min(s.rec[1], s.rec[0] + Math.max(0, t - s.at)) * 24) + 1; };
      const load = (f) => { if (!cache.has(f)) { const i = new Image(); i.src = dir + String(f).padStart(6, "0") + ".jpg"; cache.set(f, i.decode().then(() => i)); if (cache.size > 60) cache.delete(cache.keys().next().value); } return cache.get(f); };
      let shown = 0; const prev0 = K.seek;
      K.seek = (t) => { const p = prev0(t), f = frameAt(t); if (f === shown) return p; return Promise.all([p, load(f).then((i) => { g.drawImage(i, 0, 0, cv.width, cv.height); shown = f; })]); };
      v.steps.forEach((s, i) => {
        const end = (v.steps[i + 1] || { at: END }).at, b = P.scene(s.at, end), hit = s.hit ?? s.at + (s.rec[1] - s.rec[0]), purple = dark ? "#d5adef" : "#6a25a0";
        if (!s.last) for (let j = 0; j < n - (v.steps[n - 1].last ? 1 : 0); j++) el("pbar" + (j <= i ? " on" : ""), b, { left: 742 - j * 152 + "px", top: "272px" });
        const ti = P.text(b, P.field("step" + (i + 1), s.title, { label: `Step ${i + 1}`, at: s.at }).replace(/\*([^*]+)\*/g, '<span class="pu">$1</span>'), { x: 540, y: s.sub ? 340 : 380, size: 96, said: true });
        const fit = () => { ti.style.fontSize = "96px"; const w = ti.offsetWidth; if (w > 940) ti.style.fontSize = 96 * 940 / w + "px"; }; fit(); if (document.fonts) document.fonts.ready.then(fit);
        if (s.sub) P.text(b, P.field("sub" + (i + 1), s.sub, { label: `Small line ${i + 1}`, at: s.at }), { x: 540, y: 428, size: 50, cls: "small", said: true });
        let zoom = "none"; if (s.tap || s.row) { zoom = P.field("zoom" + (i + 1), s.zoom || (s.lens ? "magnifier" : "none"), { label: `Zoom on step ${i + 1}`, kind: "choice", at: s.at }); rep.fields[rep.fields.length - 1].options = ["none", "ring", "magnifier"]; }
        if (s.row && zoom !== "none") { const [x, y, w, h] = s.row; P.from(el("pring", b, { left: X + x * k - 8 + "px", top: Y + y * k - 8 + "px", width: w * k + 16 + "px", height: h * k + 16 + "px", borderRadius: "26px", borderColor: purple }), hit, { scale: 1.2 }, { scale: 1 }, 0.2); }
        if (s.row && zoom === "magnifier") { const [x, y, w, h] = s.row, z = Math.min(860 / w, 170 / h), bw = w * z, bh = h * z, c2 = document.createElement("canvas"), cy = Math.min(1425 - bh / 2, Y + (y + h / 2) * k), l = el("plens row", b, { left: 540 - bw / 2 + "px", top: cy - bh / 2 + "px", width: bw + "px", height: bh + "px", borderColor: purple }); c2.width = bw; c2.height = bh; l.appendChild(c2);   // the row itself, lifted out of the phone
          load(Math.round(s.rec[1] * 24) + 1).then((im) => { const q = 720 / im.naturalWidth; c2.getContext("2d").drawImage(im, x / q, y / q, w / q, h / q, 0, 0, bw, bh); }); P.from(l, hit + 0.06, { scale: 0.5 }, { scale: 1 }, 0.24); }
        if (s.tap && zoom !== "none") { const [x, y] = [X + s.tap[0] * k, Y + s.tap[1] * k]; P.from(el("pring", b, { left: x - 42 + "px", top: y - 42 + "px", width: "84px", height: "84px", borderRadius: "50%", borderColor: purple }), hit, { scale: 1.5 }, { scale: 1 }, 0.2);
          if (zoom === "magnifier") { const R = 150, z = 3, ly = y > 900 ? y - 300 : y + 300, e = ly + R > 1000 ? 120 : 65, lx = x > 540 ? Math.min(1080 - R - e, x + 120) : Math.max(R + e, x - 120), l = el("plens", b, { left: lx - R + "px", top: ly - R + "px", width: 2 * R + "px", height: 2 * R + "px", borderColor: purple }), c2 = document.createElement("canvas"); c2.width = c2.height = 2 * R; l.appendChild(c2);
            load(Math.round(s.rec[1] * 24) + 1).then((im) => { const q = 720 / im.naturalWidth, d = R / z / k; c2.getContext("2d").drawImage(im, (s.tap[0] - d) / q, (s.tap[1] - d) / q, 2 * d / q, 2 * d / q, 0, 0, 2 * R, 2 * R); });
            const a = Math.atan2(y - ly, x - lx), x1 = lx + Math.cos(a) * R, y1 = ly + Math.sin(a) * R, len = Math.hypot(x - x1, y - y1) - 42, ln = el("pline", b, { left: x1 + "px", top: y1 + "px", width: len + "px", background: purple, transform: `rotate(${a}rad)` }); P.show(ln, hit + 0.12); P.from(l, hit + 0.06, { scale: 0.4 }, { scale: 1 }, 0.24); } }
        if (zoom !== "none") K.sfx(hit, "click/ui-01", 0.12); P.mark(Math.min(end - 0.2, hit + 0.6), s.title.replace(/\*/g, ""));
      });
      return ph;
    };
    // P.lower(px): his picture sits px lower in the first face shot, so the title fits above his eyes. The wall above him is mirrored into the gap; nothing moves.
    let low = 0; P.lower = (px) => { low = px; };
    const lowered = (t) => { const c = document.querySelector("#face canvas"), l = o.layout[0]; if (!c) return; const on = l[0] === "face" && t < l[2] ? low : 0; c.style.marginTop = on + "px"; c.style.webkitBoxReflect = on ? "above -2px" : ""; };
    // his eyes and mouth while the title shows: [top, bottom], or null when there is no face
    const faceRoom = (until) => { if (o.layout[0][0] !== "face") return null;
      if (PTS) { const w = (t) => PTS.slice(0, Math.max(1, Math.ceil(t * 24 / EVERY))).filter(Boolean), q = (B, i, p) => { const a = B.map((b) => b[i]).sort((m, k) => m - k); return a[Math.floor((a.length - 1) * p)]; };
        const T = w(Math.min(until, o.layout[0][2])), W = w(o.layout[0][2]); if (T.length) return [q(T, 5, 0.1), q(W, 3, 0.95)]; }      // [his eyebrows while the title shows, his mouth in the whole first shot]
      const F = window.FACES && window.FACES.face; if (!F) return null;
      const B = (F.boxes || []).slice(0, Math.round(Math.min(until, o.layout[0][2]) * (window.FACES.fps || 24))).filter(Boolean); if (!B.length) return F.typical ? [F.typical[1], F.typical[3]] : null;
      const q = (i, p) => { const a = B.map((b) => b[i]).sort((m, k) => m - k); return a[Math.floor((a.length - 1) * p)]; }; return [q(1, 0.08), q(3, 0.97)]; };

    // ---------- moves: each one is a thing you can see happen, with its sound ----------
    const use = (move, at, what) => rep.moves.push({ move, at: +at.toFixed(2), what });
    P.mark = (t, label) => rep.marks.push({ t: +t.toFixed(2), label });          // a storyboard frame
    P.sfx = (t, n, v) => K.sfx(t, n, v);
    // drop: falls in and lands
    P.drop = (par, name, v) => {
      const e = el("", par, { left: 0, top: 0 }), i = P.img(name, e, { ...v, x: 0, y: 0 });
      P.show(e, v.at); tl.fromTo(e, { x: v.x, y: v.y - (v.fall || 620), rotation: P.rnd() * 7 }, { x: v.x, y: v.y, rotation: v.rot || 0, duration: 0.2, ease: "power3.in", immediateRender: false }, v.at);
      tl.fromTo(i, { scaleY: 0.86 }, { scaleY: 1, duration: 0.22, ease: "back.out(3)", immediateRender: false }, v.at + 0.2);
      if (v.sfx !== false) P.sfx(v.at + 0.2, "hit", 0.3); use("drop", v.at, name); return e;
    };
    // stack: n of the same thing, one on top of another; step = px per layer
    P.stack = (par, name, v) => { const r = []; for (let k = 0; k < v.n; k++) r.push(P.drop(par, name, { ...v, y: v.y - k * v.step, x: v.x + (k ? P.rnd() * (v.jit ?? 6) : 0), at: v.at + k * (v.gap ?? 0.12), sfx: k === 0 || k === v.n - 1, shadow: k ? "none" : "hard" })); rep.moves.splice(-v.n, v.n, { move: "stack", at: v.at, what: name }); return r; };
    // pour: n notes fly one by one from a place to a pile; returns them so they can fall, lift or turn red later
    P.pour = (par, v) => {
      const c = v.cur || "egp", out = [];
      for (let k = 0; k < v.n; k++) {
        const n = el("", par, { left: 0, top: 0 }), i = [0, 1, 0, 2][k % 4], w = (v.w || 340) * [1, 0.92, 0.97][i];
        const g = P.img(`note-${c}${i}`, n, { w, shadow: k ? "none" : "soft" }), red = P.img(`note-${c}${i}-r`, n, { w, shadow: "none" });
        const t = v.at + k * (v.gap ?? 0.083), y1 = v.to[1] - k * (v.step ?? 9.5), top = v.arc ?? Math.min(v.from[1], y1) - 220;
        tl.set(n, { x: v.from[0], y: v.from[1], autoAlpha: 0 }, 0); tl.set(red, { autoAlpha: 0 }, 0); tl.set(n, { autoAlpha: 1 }, t);
        tl.to(n, { x: v.to[0] + P.rnd() * 9, duration: 0.46, ease: "power1.inOut" }, t);
        tl.to(n, { y: top + P.rnd() * 25, duration: 0.23, ease: "power2.out" }, t).to(n, { y: y1, duration: 0.23, ease: "power2.in" }, t + 0.23);
        tl.fromTo(n, { rotation: P.rnd(-70, 70), scale: 0.8 }, { rotation: P.rnd() * 2, scale: 1, duration: 0.46, ease: "power2.out", immediateRender: false }, t);
        out.push({ e: n, g, red });
      }
      P.sfx(v.at + 0.1, "paper", 0.35); if (v.n > 6) P.sfx(v.at + v.n * 0.04, "paper", 0.3); use("pour", v.at, c + " notes"); return out;
    };
    // fall: things that were standing come down and (notes) turn red: a loss
    P.fall = (things, v) => {
      things.forEach((n, k) => { const e = n.e || n, t = v.at + (things.length - k) * 0.006, d = P.rnd();
        if (n.red) tl.set(n.red, { autoAlpha: 1 }, t).set(n.g, { autoAlpha: 0 }, t);
        tl.to(e, { x: v.x + d * (v.spread || 330), rotation: d * 120, duration: 0.62, ease: "power1.out" }, t); tl.to(e, { y: v.y + P.rnd() * 36, duration: 0.5 + P.rnd(0, 0.12), ease: "power2.in" }, t); });
      P.sfx(v.at + 0.05, "hit", 0.45); P.sfx(v.at + 0.5, "paper", 0.35); use("fall", v.at, v.what || "");
    };
    // fly: things leave the board (dir: "up" | "left" | "right"), one after another
    P.fly = (things, v) => {
      const D = { up: [0, -1500], left: [-1300, -260], right: [1300, -260] }[v.dir || "up"];
      things.forEach((n, k) => { const e = n.e || n, t = v.at + k * (v.gap ?? 0.06);
        if (v.red && n.red) tl.set(n.red, { autoAlpha: 1 }, t).set(n.g, { autoAlpha: 0 }, t);
        tl.to(e, { x: `+=${D[0] + P.rnd() * 120}`, y: `+=${D[1]}`, rotation: P.rnd(-70, 70), duration: v.dur || 0.5, ease: "power2.in" }, t); });
      P.sfx(v.at + 0.04, "whoosh", 0.25); use("fly", v.at, v.what || "");
    };
    // count: a number that runs to its value and lands exactly on it
    P.count = (par, v) => {
      const dec = v.dec || 0, f = (x) => (v.pre || "") + x.toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec }) + (v.suf || "");
      const e = P.text(par, `<bdi dir="ltr">${f(v.to)}</bdi>`, { ...v, at: null, out: v.out }), b = e.firstChild, s = { x: v.from }; b.textContent = f(v.from);
      if (v.at != null) P.from(e, v.at, { scale: 0.5 }, { scale: 1 }, 0.25);
      tl.to(s, { x: v.to, duration: v.dur || 0.6, ease: "power2.inOut", onUpdate: () => { b.innerHTML = f(s.x).replace(/٪/g, '<span class="pct">٪</span>'); } }, v.run ?? v.at ?? 0);
      P.sfx(v.run ?? v.at ?? 0, "pop", 0.3); use("count", v.run ?? v.at ?? 0, f(v.to)); return e;
    };
    // flip: one thing turns over into another (both children of the same holder)
    P.flip = (a, b, at) => { tl.set(b, { autoAlpha: 0 }, 0); tl.fromTo(a, { scaleX: 1 }, { scaleX: 0, duration: 0.12, ease: "power2.in", immediateRender: false }, at).set(a, { autoAlpha: 0 }, at + 0.12);
      tl.fromTo(b, { scaleX: 0, autoAlpha: 1 }, { scaleX: 1, autoAlpha: 1, duration: 0.25, ease: "back.out(2)", immediateRender: false }, at + 0.12); P.sfx(at, "paper", 0.3); use("flip", at, ""); };
    // swap: the same thing changes state in place (full jar -> empty jar)
    P.swap = (a, b, at) => { tl.to(a, { scaleY: 0.88, duration: 0.1 }, at).set(a, { autoAlpha: 0 }, at + 0.1); tl.set(b, { autoAlpha: 0 }, 0);
      tl.fromTo(b, { autoAlpha: 1, scaleY: 1.12 }, { autoAlpha: 1, scaleY: 1, duration: 0.25, ease: "back.out(3)", immediateRender: false }, at + 0.1); P.sfx(at + 0.1, "pop", 0.3); use("swap", at, ""); };

    // ---------- per frame: board on/off, split amount, torn edge, floor, captions ----------
    const floor = el("pfloor", PB), cap = document.getElementById("captions"), vig = document.getElementById("vignette"), sf = () => document.getElementById("splitface");
    follow.push((u) => { floor.style.top = lerp(P.FLOOR.alone, P.FLOOR.split, u) + "px"; });
    (window.CAPTIONS || []).forEach((c) => boards.flat().forEach((x) => { if (Math.abs(c.start - x) < 0.16) c.start = x; if (Math.abs(c.end - x) < 0.16) c.end = x; })); // captions change on the cut, never a flash beside it
    const prev = K.seek;
    K.seek = function (t) {
      const p = prev(t), on = boards.some(([a, b]) => t >= a && t < b), s = sf();
      PB.style.visibility = on ? "visible" : "hidden"; if (vig) vig.style.opacity = on ? "0" : "";
      const vis = on && s && s.style.visibility === "visible", u = vis ? 1 - (parseFloat(s.style.top) - 960) / 960 : 0;
      torn.style.visibility = vis ? "visible" : "hidden"; torn.style.top = (vis ? parseFloat(s.style.top) - 20 : 0) + "px";
      if (on) follow.forEach((f) => f(u, t));
      cap.style.top = lerp(CAPY, 1014, u) + "px"; cap.style.transform = `translateY(${lerp(-100, -50, u)}%)`; lowered(t);
      return p;
    };
    K.P = P;
    return P;
  };
})();
