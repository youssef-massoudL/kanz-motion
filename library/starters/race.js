/* __NAME__. Blank start: the same money in three places, year by year (runtime/kanz-paper-data.js).
 * Put the real values in, and one row «race» with its source and date in the facts of video.json: the build waits for it. */
const END = window.DURATION, t0 = 2.9, t1 = END - 4.5;
K.look();
K.pace({ defaults: "2026-10-18", bed: null });
const P = K.paper({ theme: "light", layout: [["alone", 0, END]] });
P.title(["اكتب العنوان", "*هنا*"], { until: 2.7 });
const T = P.scene(0, 2.7); P.img("egp-banknote-stack", T, { w: 600, x: 540, y: 1176, foot: true });
const R = P.scene(2.7, END);
const r = P.race(R, { fact: "race", t0, t1, years: [2022, 2023, 2024, 2025], series: [
  { key: "a", name: "الأول", icon: "gold-bars", w: 128, values: [1000, 1500, 2000, 3000] },
  { key: "b", name: "التاني", icon: "note-usd-flat", w: 120, values: [1000, 1200, 1500, 1800] },
  { key: "c", name: "كاش", icon: "egp-banknote-stack", w: 112, values: [1000, 1000, 1000, 1000] },
] });
P.FLOOR.alone = r.base;
r.punch("a", t1 + 0.05); P.sfx(t1 + 0.05, "hit", 0.4);
P.mark(t0 + 0.3, "The start"); P.mark(t1 + 0.4, "The answer"); P.mark(END - 0.5, "The end");
K.finish();
