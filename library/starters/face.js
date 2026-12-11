/* __NAME__. Blank start for a reel with his face: write the title, then add a board where the line needs one (docs/PAPER-KIT.md). */
const N = __FRAMES__, END = window.DURATION;
K.look();
K.pace({ defaults: "2026-10-18" });
const P = K.paper({ n: N, theme: "light", layout: [["face", 0, END]] });   // a board: [["face", 0, a0], ["split", a0, a1], ["face", a1, END]], then const A = P.scene(a0, a1)
P.title(["اكتب العنوان", "*هنا*"]);
P.mark(END - 0.4, "Ends on his face");
K.finish();
