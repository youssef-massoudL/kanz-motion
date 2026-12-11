/* __NAME__. Blank start for a video without his face: the title over one object, then one P.scene per idea (docs/PAPER-KIT.md).
 * What is said or shown as text: build/timing.js. His voice: replace audio/voice.wav (it is silence now). */
const END = window.DURATION, F = 1262, t0 = 3;
K.look();
K.pace({ defaults: "2026-10-18", bed: null });
const P = K.paper({ theme: "light", layout: [["alone", 0, END]] }); P.FLOOR.alone = F;
P.title(["اكتب العنوان", "*هنا*"], { until: t0 });
const T = P.scene(0, t0); P.img("egp-banknote-stack", T, { w: 560, x: 540, y: F - 4, foot: true });
const A = P.scene(t0, END); P.drop(A, "house", { x: 540, y: F - 232, w: 550, at: t0 + 0.1 });
P.mark(t0 + 1, "First idea"); P.mark(END - 0.4, "The end");
K.finish();
