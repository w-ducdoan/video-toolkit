/* The drawings, one shot per line of the script. docs/looks-and-drawing.md lists every piece you can use. */

/* One scale for every amount: 6 pixels for each $1M */
const M1 = 6;
/* a block of money: x = left edge, from and size in $M, counted up from the ground */
const block = (x, wide, from, size, col, name, k = 1) => {
  if (k <= 0 || size <= 0) return;
  re(x, Y - (from + size) * M1, wide, size * M1, col, N, 7);
  if (size > 12) tx(x + wide / 2, Y - (from + size / 2) * M1 + 16, name, 46, N);
};

shot({ say: "The owners put", head: [[null, "The owners put in|~b$40 million"], ["get", "They get back|~rzero"]],
  draw(s, w) {
    street();
    const t = w("zero", -.1), k = p(t, .3, back), gone = p(w("get", -.1), .5, ei);
    man(690, Y + jump(t), 1.2, mx(REACH, HIPS, k));
    pockets(k, 690, Y + jump(t), 1.2);
    if (gone < 1) g(300, Y - 210 - gone * 420, 1, 0, () => coin(0, 0, 130, "$40M", BL), 1 - gone);
  },
  sounds: (s, w) => [[w("$40"), "pop"], [w("zero"), "land"]] });

shot({ say: "They bought Zorptastic", head: [[null, "The price|$100 million"], ["$60", "~g$60 million|was a loan"]],
  draw(s, w) {
    street(0, 0);
    bld(90, Y, { w: 380, rows: 5, cols: 4 });
    const a = p(w("$100", -.1), .5, eio), b = p(w("$60", -.1), .4);
    if (a > 0 && b < 1) g(0, 0, 1, 0, () => block(620, 320, 0, 100 * a, WH, a > .9 ? "$100M" : ""), 1 - b);
    if (b > 0) g(0, 0, 1, 0, () => { block(620, 320, 0, 60, G, "LOAN $60M"); block(620, 320, 60, 40, BL, "OWNERS $40M"); }, b);
  },
  sounds: (s, w) => [[w("$100"), "land"], [w("$60"), "pop"]] });

shot({ say: "Then kids stopped", head: [[null, "Kids stop|buying the toys"], ["sells", "Now it sells for|~r$50 million"]],
  draw(s, w) {
    street(0, 0);
    const off = p(w("stopped", -.1), 1.4, lin), fall = p(w("sells", -.1), .8, eio);
    bld(90, Y, { w: 380, rows: 5, cols: 4, lit: 1 - .8 * off });
    ghost(620, Y, 320, 600);
    block(620, 320, 0, lerp(100, 50, fall), WH, fall > .95 ? "$50M" : fall > 0 ? "" : "$100M");
  },
  sounds: (s, w) => [[w("stopped"), "pop"], [w("$50", .2), "land"]] });

shot({ say: "The lenders get", head: "Lenders get|~gpaid first", note: "Made-up numbers. The lenders are owed $60M.",
  draw(s, w) {
    street(0, 0);
    const k = p(w("all", -.1), 1.1, eio);
    bucket(300, Y - 4, 360, 50 / 60 * k, G, "LENDERS $60M");
    bucket(780, Y - 4, 240, 0, BL, "OWNERS $40M");
    if (k < 1) g(300, lerp(Y - 520, Y - 420, k), 1 - k * .7, 0, () => coin(0, 0, 105, "$50M", G));
  },
  sounds: (s, w) => [[w("first"), "pop"], [w("goes", .2), "land"]] });

shot({ say: "The owners are", head: [[null, "Owners are|last in line"], ["nothing", "Nothing left|~rfor the owners"]], note: "Made-up numbers. $50M from the sale, $60M owed.", join: "cut",
  draw(s, w) {
    street(0, 0);
    bucket(300, Y - 4, 360, 50 / 60, G, "LENDERS $60M");
    bucket(780, Y - 4, 240, 0, BL, "OWNERS $40M");
    g(300, Y - 420, p(s + .1, .3, back), 0, () => tx(0, 0, "GOT $50M", 52, G));
    g(780, Y - 420, p(w("nothing", -.1), .3, back), 0, () => tx(0, 0, "GOT $0", 52, RD));
    moth(780, Y - 300, w("nothing", .1));
  },
  sounds: (s, w) => [[w("nothing"), "land"]] });

shot({ say: "That's the deal", head: [[null, "Owners can|~nwin the most"], ["lose", "Owners also|~rlose first"]],
  draw(s, w) {
    street();
    const t = w("lose", -.1), k = p(t, .3, back);
    man(330, Y, 1.05, STAND, { hat: 1 });
    bag(500, Y - 6, .9, "$", G);
    man(780, Y + jump(t), 1.05, mx(UP, SHRUG, k));
    pockets(k, 780, Y + jump(t), 1.05);
    under(330, "LENDER", p(s + .1, .3));
    under(780, "OWNER", p(s + .25, .3));
  },
  sounds: (s, w) => [[w("win"), "pop"], [w("lose"), "land"]] });
