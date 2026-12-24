/* The drawings. One shot for each idea, in script order.
   say   = the first words of the line it starts on, copied from "text" in scenes.json
   head  = the headline; "|" starts the second line; ~r ~g ~n ~b turn the rest of a line red, gold, green or blue;
           a list changes it when a word is spoken
   draw  = the picture; w("word") is the second that word is spoken, p(...) moves from 0 to 1
   docs/looks-and-drawing.md lists every piece. Everything stands on the ground line, Y. */

shot({ say: "Start with", head: "A ~rsurprising|~wnumber",
  draw(s, w) {
    street();
    const t = w("surprising", -.1), k = p(t, .3, back);
    man(540, Y + jump(t), 1.2, mx(STAND, SHRUG, k));
    bubble(720, Y - 620, "$?", k, { size: 80 });
  },
  sounds: (s, w) => [[w("surprising"), "land"]] });

shot({ say: "Then say who", head: "Who it|happened to",
  draw(s, w) {
    street();
    bld(140, Y, { rows: 5 * p(s, .8, eio), cols: 4 });
    const [x, step] = inWalk(s, 1150, 780, 1);
    man(x, Y, 1.1, step || HIPS);
  },
  sounds: (s, w) => [[s + .2, "pop"]] });

shot({ say: "Show the loan", head: [[null, "The loan"], ["$100", "The loan|~g$100 million"]],
  draw(s, w) {
    street();
    const t = w("$100", -.05), k = p(t, .28, ei);
    if (T > t) ball(330, Y - 204 - (1 - k) * 800, 200, "$100M", 0, "THE LOAN", 92);
    man(790, Y, 1.15, mx(STAND, SCR, p(t + .3, .3)));
  },
  sounds: (s, w) => [[w("$100", .23), "land"]] });

shot({ say: "End with", head: "One thing|to remember",
  draw(s, w) {
    street();
    man(540, Y, 1.25, mx(STAND, TIP, p(w("remember", -.4), .4)), { hat: 1, tip: p(w("remember", -.2), .4) });
  },
  sounds: (s, w) => [[w("remember"), "pop"]] });
