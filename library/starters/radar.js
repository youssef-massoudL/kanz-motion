/* __NAME__. Blank start: one thing the app does, on the real recording (new ... --app recording.mp4). One step per tap.
 * rec = the seconds of the recording that play; tap [x, y] or row [x, y, w, h] in recording pixels (720 wide); zoom: "none" | "ring" | "magnifier". */
const END = window.DURATION;
K.look();
K.pace({ defaults: "2026-10-18", bed: null });
const P = K.paper({ theme: "light", layout: [["alone", 0, END]] });
P.title(["اكتب العنوان", "*هنا*"], { until: 1.8 });
P.app({ steps: [
  { at: 1.8, title: "الخطوة *الأولى*", sub: "سطر صغير", rec: [0, 0.8], tap: [360, 700] },
  { at: 5, title: "الخطوة *الأخيرة*", rec: [0.8, 1.6], last: true },
] });
K.finish();
