/* The drawings, one shot per line of the script. docs/looks-and-drawing.md lists every piece you can use. */

/* The bill and the earnings share one scale: 0.95 pixels for every $1,000 */
const BILL = 570, EARN = 475;

shot({ say: "This coffee chain", head: "Growing Fast, *Can't Pay*", pop: "can't",
  draw(s, w) {
    street();
    const rows = 2 + 3 * p(w("growing", -.2), 1.1, eio);
    bld(130, Y, { rows, cols: 4, from: 2 });
    const t = w("can't", -.1), k = p(t, .3, back);
    man(790, Y + jump(t), 1.15, mx(POCK, HIPS, k));
    pockets(k, 790, Y + jump(t), 1.15);
  },
  sounds: (s, w) => [[w("growing"), "pop"], [w("can't"), "land"]] });

shot({ say: "Wobbly Llama borrowed", head: [[null, "It Takes a Loan"], ["$6", "It Borrows $6 Million"]],
  draw(s, w) {
    street();
    const t = w("$6", -.05), hit = t + .28, k = p(t, .28, ei);
    man(560, Y, 1.05, mx(STAND, UP, p(s, .3)));
    if (T > t) ball(265, Y - 194 - (1 - k) * 800, 190, "$6M", 0, "THE LOAN", 92);
    const open = w("open", -.05);
    [0, 1].forEach(i => bld(690 + i * 170, Y, { w: 150, rows: 2, cols: 2, fh: 70, name: null, k: p(open + i * .25, .35, back) }));
  },
  sounds: (s, w) => [[w("$6", .23), "land"], [w("open"), "pop"], [w("open", .25), "pop"]] });

shot({ say: "At 10%", head: [[null, "At 10% Interest"], ["$600,000", "*$600,000* a Year"]], note: "Made-up numbers. $6M x 10%, with the loan staying at $6M.",
  draw(s, w) {
    street(0, 0);
    const t = w("$600,000", -.1);
    bill(760, Y - 6, BILL, lerp(.3, 1, p(t, .6, eio)), { total: "$600K" });
    man(330, Y, 1.15, mx(STAND, SCR, p(t + .2, .3)));
    if (T > t + .5) sweat(385, Y - 490, 1);
  },
  sounds: (s, w) => [[s + .2, "pop"], [w("$600,000", .3), "land"]] });

shot({ say: "But the shops", head: [[null, "What the Shops Make"], ["$500,000", "$500,000 a Year"]], note: "Made-up numbers. Bar and bill drawn to one scale.",
  draw(s, w) {
    street(0, 0);
    bill(760, Y - 6, BILL, 1, { total: "$600K" });
    bar(180, 300, EARN, { name: "SHOPS EARN", value: "$500K", k: p(w("$500,000", -.3), .5, back) });
  },
  sounds: (s, w) => [[w("$500,000", .1), "land"]] });

shot({ say: "So every year", head: [[null, "Every Year It Falls"], ["$100,000", "*$100,000* Short"]], note: "Made-up numbers. Bar and bill drawn to one scale.", join: "cut",
  draw(s, w) {
    street(0, 0);
    bill(760, Y - 6, BILL, 1, { total: "$600K" });
    bar(180, 300, EARN, { name: "SHOPS EARN", value: "" });
    redline(BILL + 6, p(s + .1, .5), 120, 570);
    const k = p(w("$100,000", -.1), .3, back);
    if (k > 0) { re(180, Y - BILL - 2, 300, (BILL - EARN) * k, null, RD, 7, 0, [16, 12]); g(330, Y - BILL + 68, k, 0, () => tx(0, 0, "$100K SHORT", 44, RD)); }
  },
  sounds: (s, w) => [[w("$100,000"), "land"]] });

shot({ say: "Growing isn't enough", head: [[null, "Growing Isn't Enough"], ["What", "Earn More Than You Owe"]],
  draw(s, w) {
    const t = T - s, r = 170;
    slope(7, 1215, t * 620, () => {
      ball(lerp(-160, 230, p(s, .7)), -r - 2, r, "THE LOAN", t * 260, null, 58);
      speed(lerp(-460, -40, p(s, .7)), -300);
      man(740 + 50 * p(w("cover"), .5), -6, 1.1, run(t * 19));
    });
  },
  sounds: (s, w) => [[s + .2, "whoosh"], [w("cover"), "pop"]] });
