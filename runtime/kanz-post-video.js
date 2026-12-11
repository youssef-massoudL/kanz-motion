/* News as a video (docs/POSTS.md): one story in six newspaper scenes, 1080x1920, no voice. Youssef picked the storyboard on 11 Dec 2026.
 * The boards hold the numbers, the paper strip (`say`) holds the sentence. engine/post.py board shows each scene finished; KP.video() plays them.
 * Every scene is a clean cut. What moves is marked data-in="drop|pop|up|grow|fly|line" data-at="seconds after the cut". */
(function () {
  const KP = window.KP, { F, T, CT, mid, rule, hatch, box, photo, obj, chart, pct, logo, col, esc, EDU } = KP, ART = window.KPOST.art;
  const move = (how, at, h) => `<div data-in=${how} data-at=${at} style="position:absolute;inset:0"><div class=in>${h}</div></div>`;
  const head = () => logo(425, 262, 230) + `<div data-t data-fit=330 class=t style="right:60px;top:276px;font-size:44px">${F(window.KPOST.section || "أخبار السوق")}</div><div data-free style="left:60px;top:280px;font-size:32px">${esc(window.KPOST.date)}</div><div style="left:60px;top:342px;width:960px;height:11px;border-top:6px solid;border-bottom:2px solid"></div>`;
  const say = (d, at = 0.7) => (d.say ? move("pop", at, `<div class=hard style="position:absolute;left:70px;top:1400px;width:940px"><div data-t data-high=150 style="background:#fffdf8;padding:22px 24px 30px;text-align:center;font-size:54px;line-height:1.42;clip-path:polygon(0 3%,22% 0,52% 3%,79% 0,100% 2%,99% 50%,100% 98%,70% 100%,41% 97%,12% 100%,0 98%,1% 52%)">${F(d.say)}</div></div>`) : "");
  const src = (d) => `<div data-t data-fit=960 style="left:60px;width:960px;top:1574px;text-align:center;font-size:28px;color:var(--mut);white-space:nowrap">${d.source ? F(d.source) + " · " : ""}${EDU}</div>`;
  const notes = (c) => [[650, 900, -12], [760, 1030, 9], [690, 1180, -5]].map((a, i) => move("fly", 0.55 + i * 0.18, `<img src="${ART}post/note-${c}-r.png" class=hard style="position:absolute;left:${a[0]}px;top:${a[1]}px;width:300px;transform:rotate(${a[2]}deg)">`)).join("");
  Object.assign(KP.TALL, {
    "v-ask": (d) => head() + CT(d.title, 392, 136, "line-height:1.22") + move("drop", 0.1, obj(d.object, 130, 750, 820, 560, { foot: 1, ink: "" })) + move("pop", 1, CT(d.ask, 1330, 134)) + src(d),
    "v-drop": (d) => head() + CT(d.big, 372, 400, `line-height:1.1;color:${col(d.tone)}`) + CT(d.unit, 806, 110) + obj(d.object, 60, 950, 640, 440, { foot: 1, ink: "" }) + notes(d.note || "usd") + say(d, 1.2) + src(d),
    "v-bars": (d) => { const mx = Math.max(...d.bars.map((b) => Math.abs(b.pct))), n = d.bars.length, c = 930 / n, w = Math.min(200, c - 60); return head() + CT(d.title, 384, 170) + box(60, 610, 960, 730) + d.bars.map((b, i) => { const x = 1005 - c * (i + 0.5), H = (Math.abs(b.pct) / mx) * 450, g = b.pct < 0, y = g ? 656 : 1280 - H; return move("grow", 0.08 + i * 0.3, `<div style="position:absolute;transform-origin:50% ${g ? 0 : 100}%;left:${x - w / 2}px;top:${y}px;width:${w}px;height:${H}px;border:4px solid #17121c;${hatch(g ? "var(--red)" : "var(--pu)")}"></div>`) + move("pop", 0.34 + i * 0.3, mid(pct(b.pct), x - c / 2, g ? y + H + 8 : y - 190, c, 88, `position:absolute;color:${g ? "var(--red)" : "var(--pu)"}`) + mid(F(b.name), x - c / 2, g ? y + H + 120 : y - 78, c, 50, "position:absolute", "")); }).join("") + rule(64, d.bars[0].pct < 0 ? 652 : 1280, 952, 8) + say(d, 1.4) + src(d); },
    "v-why": (d) => head() + CT(d.title, 384, 170) + photo(d.photo, 60, 606, 960, 430) + move("up", 0.5, T(d.line, "position:absolute;right:60px;top:1066px;font-size:86px")) + move("pop", 0.9, T(d.big, "position:absolute;right:60px;top:1150px;font-size:190px;line-height:1.15;color:var(--pu)", 540)) + move("up", 1.2, `<div data-t data-high=190 style="position:absolute;left:70px;top:1180px;width:380px;font-size:56px;line-height:1.4">${F(d.text)}</div>`) + say(d, 1.6) + src(d),
    "v-chart": (d) => head() + CT(d.big, 372, 250, `line-height:1.15;color:${col(d.tone)}`) + mid(F(d.text), 60, 664, 960, 50, "", "") + chart(d.chart, 60, 760, 960, 600, 24, 66, 44) + say(d, 1.9) + src(d),
    "v-end": (d) => head() + CT(d.title, 392, 176, "line-height:1.2") + move("drop", 0.1, obj(d.object, 190, 830, 700, 540, { foot: 1 })) + say(d, 0.8) + src(d),
  });

  // the timeline: K.seek(t) of kanz.js drives it, so engine/render.py films it like any other video
  KP.video = async () => {
    const K = window.K, tl = K.tl, root = document.getElementById("s"); let t = 0;
    K.fps = 24; K.mix = 2; K.bed = null; root.className = "news"; root.style.width = "1080px"; root.style.height = "1920px";
    window.KPOST.pages.forEach((d, i) => {
      const s = document.createElement("div"); s.className = "kp"; s.style.cssText = "position:absolute;inset:0;width:1080px;height:1920px"; s.innerHTML = KP.draw(d, "story"); root.appendChild(s);
      const end = t + (d.secs || 5), from = (e, a, b, at, dur, ease) => tl.fromTo(e, { autoAlpha: 1, ...a }, { autoAlpha: 1, ...b, duration: dur, ease, immediateRender: false }, at);
      tl.set(s, { autoAlpha: i ? 0 : 1 }, 0); if (i) { tl.set(s, { autoAlpha: 1 }, t); K.sfx(t, "paper/page-turn-01", 0.3); } if (i < window.KPOST.pages.length - 1) tl.set(s, { autoAlpha: 0 }, end);
      s.querySelectorAll("[data-in]").forEach((w) => {
        const e = w.firstChild, how = w.dataset.in, first = i === 0 && how === "drop", at = t + (first ? 0 : +w.dataset.at); if (!first) tl.set(e, { autoAlpha: 0 }, 0);
        if (how === "drop") { from(e, { y: first ? -70 : -900 }, { y: 0 }, at, first ? 0.3 : 0.42, "power2.in"); K.sfx(at + 0.26, "hit/wood-light-01", 0.4); }
        else if (how === "pop") { from(e, { scale: 0.86 }, { scale: 1 }, at, 0.22, "back.out(2.2)"); K.sfx(at, "pop/pluck-01", 0.28); }
        else if (how === "up") from(e, { y: 50 }, { y: 0 }, at, 0.28, "power3.out");
        else if (how === "grow") { const b = e.firstChild; tl.set(e, { autoAlpha: 1 }, at); tl.fromTo(b, { scaleY: 0.02 }, { scaleY: 1, duration: 0.4, ease: "power2.out", immediateRender: false }, at); K.sfx(at, "hit/soft-medium-01", 0.3); }
        else if (how === "fly") { from(e, { x: -260, y: 40, rotation: -8 }, { x: 0, y: 0, rotation: 0 }, at, 0.36, "power2.out"); K.sfx(at, "whoosh", 0.16); }
      });
      s.querySelectorAll(".cut").forEach((c) => { const last = c.classList.contains("last"); c.querySelectorAll("path").forEach((p) => { p.style.strokeDasharray = "1000 2000"; tl.set(p, { strokeDashoffset: 1000, autoAlpha: 0 }, 0); tl.set(p, { autoAlpha: 1 }, t + (last ? 1.5 : 0.25)); tl.fromTo(p, { strokeDashoffset: 1000 }, { strokeDashoffset: 0, duration: last ? 0.3 : 1.2, ease: last ? "power2.in" : "power1.inOut", immediateRender: false }, t + (last ? 1.5 : 0.25)); }); if (last) K.sfx(t + 1.5, "hit/soft-heavy-03", 0.4); });
      s.querySelectorAll(".end").forEach((e) => { tl.set(e, { autoAlpha: 0 }, 0); tl.set(e, { autoAlpha: 1 }, t + 1.8); });
      t = end;
    });
    tl.set({}, {}, t); K.duration = t;
    await document.fonts.ready; KP.small = KP.fit(root); K.seek(0); KP.ready = true;
  };
})();
