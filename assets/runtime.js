// Builds the paused GSAP timeline HyperFrames seeks through. Seek-safe by design:
// every animation is placed at an absolute time, nothing depends on wall clock.
(function () {
  const tl = gsap.timeline({ paused: true });
  const BEAT_SECONDS = 2.5;

  const ENTRANCES = {
    rise: { from: { y: 70, opacity: 0 }, to: { y: 0, opacity: 1, duration: 0.5, ease: "power3.out" } },
    fade: { from: { opacity: 0 }, to: { opacity: 1, duration: 0.4, ease: "power1.out" } },
    pop: { from: { scale: 0.86, opacity: 0 }, to: { scale: 1, opacity: 1, duration: 0.42, ease: "back.out(1.7)" } },
  };

  window.SCENE_CUES.forEach((cue) => {
    const scene = document.getElementById(cue.id);
    const span = cue.end - cue.start;
    const entering = [...scene.querySelectorAll("[data-in]")];
    // Stagger across the first third of the scene so items land as they are spoken.
    const gap = Math.min(0.5, (span * 0.33) / Math.max(entering.length, 1));

    entering.forEach((el, i) => {
      const e = ENTRANCES[el.dataset.in];
      // Items with data-at land as they are spoken; the rest stagger in.
      const at = el.dataset.at ? parseFloat(el.dataset.at) : cue.start + 0.05 + i * gap;
      tl.fromTo(el, e.from, { ...e.to }, at);
    });

    // Step the framing in every few seconds so a long scene never sits still.
    if (cue.beats) {
      let zoom = 1;
      for (let beat = BEAT_SECONDS; beat < span - 1; beat += BEAT_SECONDS) {
        const next = Math.min(zoom + 0.02, 1.06);
        tl.fromTo(
          scene,
          { scale: zoom },
          { scale: next, duration: 0.22, ease: "power2.out", immediateRender: false },
          cue.start + beat
        );
        zoom = next;
      }
    }

    // The sweep covers the screen at the moment the scene changes.
    const wipe = document.getElementById("wipe");
    if (cue.wipe && wipe) {
      tl.fromTo(
        wipe,
        { x: -1080 },
        { x: 1080, duration: 0.4, ease: "power2.inOut", immediateRender: false },
        cue.start - 0.2
      );
    }

    // A slow push-in keeps still images from looking frozen.
    const stills = [...scene.querySelectorAll(".kb")];
    const behind = document.getElementById(cue.id + "-bg");
    if (behind && behind.classList.contains("kb")) stills.push(behind);
    stills.forEach((el) => {
      tl.fromTo(el, { scale: 1 }, { scale: 1.09, duration: span, ease: "none" }, cue.start);
    });

    scene.querySelectorAll(".count").forEach((el) => {
      const state = { v: parseFloat(el.dataset.from) };
      const to = parseFloat(el.dataset.to);
      const decimals = parseInt(el.dataset.decimals, 10);
      tl.to(
        state,
        {
          v: to,
          duration: Math.min(1.6, span * 0.6),
          ease: "power2.out",
          onUpdate: () => {
            el.textContent = state.v.toFixed(decimals);
          },
        },
        cue.start + 0.2
      );
    });

    // Price paths draw one segment at a time, toward the point being spoken.
    scene.querySelectorAll("[data-draw]").forEach((el, i) => {
      const at = el.dataset.at ? parseFloat(el.dataset.at) : cue.start + 0.4 + i * 0.6;
      const dur = el.dataset.dur ? parseFloat(el.dataset.dur) : 0.45;
      tl.fromTo(el, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: dur, ease: "power1.inOut" }, at);
    });

    // Dotted money-flow paths keep marching for the whole scene.
    // A path with data-stop freezes there and turns red: the flow has broken.
    const BREAK = getComputedStyle(document.body).getPropertyValue("--bad").trim() || "#ff5a4e";
    scene.querySelectorAll(".ant").forEach((el) => {
      const stop = el.dataset.stop ? parseFloat(el.dataset.stop) : cue.end;
      const run = Math.max(stop - cue.start, 0.1);
      tl.fromTo(el, { strokeDashoffset: 0 }, { strokeDashoffset: -run * 48, duration: run, ease: "none" }, cue.start);
      if (el.dataset.stop) tl.to(el, { stroke: BREAK, duration: 0.25 }, stop);
    });
    scene.querySelectorAll(".mf-label [data-stop]").forEach((el) => {
      tl.to(el, { color: BREAK, duration: 0.25 }, parseFloat(el.dataset.stop));
    });

    // A dot travels each path, on a loop, once the path has drawn in.
    scene.querySelectorAll(".packet").forEach((el) => {
      const path = document.getElementById(el.dataset.path);
      const at = el.dataset.at ? parseFloat(el.dataset.at) : cue.start + 1;
      const lap = 1.4;
      const stop = el.dataset.stop ? parseFloat(el.dataset.stop) : cue.end;
      const laps = Math.max(1, Math.floor((stop - at) / lap));
      const total = path.getTotalLength();
      const state = { t: 0 };
      const place = () => {
        const p = path.getPointAtLength(state.t * total);
        el.setAttribute("cx", p.x);
        el.setAttribute("cy", p.y);
      };
      place();
      tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: 0.2, immediateRender: true }, at);
      tl.fromTo(state, { t: 0 }, { t: 1, duration: lap, ease: "power1.inOut", repeat: laps - 1, onUpdate: place, immediateRender: false }, at);
      if (el.dataset.stop) tl.to(el, { opacity: 0, duration: 0.15 }, stop);
    });

    // A highlighter sweeps across the pull-quote.
    scene.querySelectorAll("[data-mark]").forEach((el) => {
      const at = el.dataset.at ? parseFloat(el.dataset.at) : cue.start + 1.0;
      tl.fromTo(el, { backgroundSize: "0% 100%" }, { backgroundSize: "100% 100%", duration: 1.1, ease: "power1.inOut" }, at);
    });

    scene.querySelectorAll(".fill").forEach((el, i) => {
      const row = el.closest(".row");
      const at = row && row.dataset.at ? parseFloat(row.dataset.at) + 0.1 : cue.start + 0.25 + i * 0.3;
      tl.fromTo(el, { width: "0%" }, { width: el.dataset.width + "%", duration: 0.9, ease: "power2.out" }, at);
    });
  });

  // Highlight only the word being spoken, then return it to its resting look.
  const theme = getComputedStyle(document.body);
  // Themes with plain captions (no word boxes) set --cap-karaoke: 0 and skip the per-word highlight.
  const karaoke = theme.getPropertyValue("--cap-karaoke").trim() !== "0";
  const spokenBackground = theme.getPropertyValue("--cap-on").trim();
  const spokenInk = theme.getPropertyValue("--cap-on-ink").trim();
  const restingBackground = theme.getPropertyValue("--cap-bg").trim();
  if (karaoke) document.querySelectorAll("#captions .cap").forEach((line) => {
    const words = [...line.querySelectorAll(".w")];
    words.forEach((el, i) => {
      const resting = el.classList.contains("hot") ? spokenBackground : theme.getPropertyValue("--cap-ink").trim();
      tl.set(el, { backgroundColor: spokenBackground, color: spokenInk }, parseFloat(el.dataset.t));
      if (i + 1 < words.length) {
        tl.set(el, { backgroundColor: restingBackground, color: resting }, parseFloat(words[i + 1].dataset.t));
      }
    });
  });

  window.__timelines = window.__timelines || {};
  window.__timelines["main"] = tl;
  tl.seek(0);
})();
