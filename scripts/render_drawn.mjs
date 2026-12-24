/* Renders a drawn video. Several hidden browser windows each draw one section of it and hand the
   frames to FFmpeg, all on this computer.

   node render_drawn.mjs --project <folder> --out <video.mp4> --browser <chrome.exe>
                         [--sections 6] [--from <first new frame> --old <earlier video.mp4>]

   With --from, the frames before it are copied from the earlier video and only the rest is drawn.
   --from has to be a frame the earlier video can be cut at; "vid end" works that out. */
import http from "node:http";
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import os from "node:os";

const arg = Object.fromEntries(process.argv.slice(2).join("\n").split(/(?:^|\n)--/).filter(Boolean).map(x => x.split("\n")));
const FPS = 30, STUCK = 90000;
const render = path.join(arg.project, "render"), out = path.resolve(arg.out);
const total = Math.round(JSON.parse(fs.readFileSync(path.join(render, "cues.json"), "utf8")).END * FPS);
const first = +(arg.from || 0), count = total - first;
const cores = os.cpus().length;
const sections = Math.min(+(arg.sections || Math.max(2, Math.min(8, Math.floor(cores / 2)))), Math.max(1, Math.floor(count / 15)));
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "vid-")), started = Date.now();
const page = fs.readFileSync(path.join(render, "frames.html"));
const work = [];
let finished = 0, moved = Date.now(), ending = false;
const elapsed = () => ((Date.now() - started) / 1000).toFixed(0) + "s";

function stop(code, message) {
  if (ending) return;
  ending = true;
  if (message) console.error(message);
  for (const w of work) { w.browser.kill(); if (code) w.ffmpeg.kill(); }
  /* the browsers need a moment to let go of their folders */
  setTimeout(() => { try { fs.rmSync(tmp, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch {} process.exit(code); }, 600);
}

const server = http.createServer((request, response) => {
  if (request.method === "GET") { response.setHeader("content-type", "text/html"); return response.end(page); }
  const [, kind, k] = request.url.split("/"), w = work[+k];
  if (kind === "f") {
    w.frames++; moved = Date.now();
    request.on("data", d => { if (!w.ffmpeg.stdin.write(d)) { request.pause(); w.ffmpeg.stdin.once("drain", () => request.resume()); } });
    request.on("end", () => response.end());
  } else if (kind === "done") { response.end(); w.ffmpeg.stdin.end(); w.browser.kill(); }
  else { let text = ""; request.on("data", d => text += d); request.on("end", () => stop(1, "A drawing failed: " + text)); }
});

server.listen(0, "127.0.0.1", () => {
  const port = server.address().port;
  for (let k = 0; k < sections; k++) {
    const a = first + Math.round(count * k / sections), b = first + Math.round(count * (k + 1) / sections), file = path.join(tmp, `s${k}.mp4`);
    const ffmpeg = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-framerate", "" + FPS, "-c:v", "png", "-i", "-",
      "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-threads", "2", "-g", "60",
      "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", file], { stdio: ["pipe", "inherit", "inherit"] });
    ffmpeg.stdin.on("error", () => {});
    const browser = spawn(arg.browser, ["--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--mute-audio",
      "--disable-background-timer-throttling", "--disable-renderer-backgrounding", `--user-data-dir=${path.join(tmp, "p" + k)}`,
      `http://127.0.0.1:${port}/?a=${a}&b=${b}&k=${k}`], { stdio: "ignore" });
    browser.on("error", e => stop(1, "The browser did not start: " + e.message));
    ffmpeg.on("error", e => stop(1, "FFmpeg did not start: " + e.message));
    ffmpeg.on("close", code => { if (ending) return; if (code) return stop(1, `FFmpeg stopped with code ${code} in section ${k + 1}`); if (++finished === sections) join(); });
    work[k] = { frames: 0, want: b - a, ffmpeg, browser, file };
  }
  console.log(`drawing ${count} frames in ${sections} sections`);
});
const report = setInterval(() => {
  console.log(elapsed(), work.reduce((a, w) => a + w.frames, 0) + "/" + count + " frames");
  if (Date.now() - moved > STUCK && finished < sections) stop(1, "Nothing was drawn for 90 seconds. Close some programs and try again with --sections 2.");
}, 15000);
process.on("SIGINT", () => stop(1, "stopped"));

function join() {
  clearInterval(report); server.close();
  const missing = work.filter(w => w.frames !== w.want);
  if (missing.length) return stop(1, "Frames are missing: " + missing.map(w => `${w.frames} of ${w.want}`).join(", "));
  const files = work.map(w => w.file);
  if (first) {
    const head = path.join(tmp, "head.mp4");
    const cut = spawnSync("ffmpeg", ["-v", "error", "-y", "-i", path.resolve(arg.old), "-map", "0:v", "-c", "copy", "-frames:v", "" + first, head], { encoding: "utf8" });
    if (cut.status) return stop(1, cut.stderr);
    files.unshift(head);
  }
  const list = path.join(tmp, "list.txt");
  fs.writeFileSync(list, files.map(f => `file '${f.replace(/\\/g, "/").replace(/'/g, "'\\''")}'`).join("\n"));
  const r = spawnSync("ffmpeg", ["-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", list, "-i", path.join(render, "voice.wav"), "-map", "0:v", "-map", "1:a",
    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], { encoding: "utf8" });
  if (r.status) return stop(1, r.stderr);
  console.log(`wrote ${out}: ${total} frames (${count} new) in ${elapsed()}`);
  stop(0);
}
