/* __NAME__. Blank start: the word opens large, then rolls into what it means. Every line in build/timing.js takes that same large spot by itself. */
const END = window.DURATION, F = 1404;
K.look();
K.pace({ defaults: "2026-10-18", bed: null });
const P = K.paper({ theme: "light", layout: [["alone", 0, END]] }); P.FLOOR.alone = F;
P.title(["اكتب العنوان"], { small: 2 });
const S = P.scene(0, END); P.drop(S, "egp-banknote-stack", { x: 540, y: F - 4, w: 400, foot: true, at: 0.15 });
P.mark(3.2, "What it means"); P.mark(END - 0.5, "The end");
K.finish();
