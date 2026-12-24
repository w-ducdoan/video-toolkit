"""Talk to Concat's MCP server over stdio, so a script can drive a whole edit in one go.

Big builds go through here rather than one MCP tool call at a time from chat: every
Concat edit returns the whole timeline, and a few hundred of those would fill Claude's
context. Only what the script prints comes back.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

EXE = Path(os.environ.get("CONCAT_EXE", Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Concat" / "concat.exe"))
LOG = Path(__file__).resolve().parent.parent / ".cache" / "concat-mcp.log"


class ConcatError(RuntimeError):
    pass


class Concat:
    """One headless Concat engine. Edits live in memory until project_save."""

    def __init__(self, mode="headless"):
        if not EXE.exists():
            sys.exit(f"Concat is not installed ({EXE}). It is a free video editor; README.md says how to get it.")
        LOG.parent.mkdir(parents=True, exist_ok=True)
        self.proc = subprocess.Popen(
            [str(EXE), "--mcp", mode], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=open(LOG, "ab"), text=True, encoding="utf-8", bufsize=1,
        )
        self.next_id = 0
        self._request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                     "clientInfo": {"name": "video-hq", "version": "1"}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _send(self, message):
        self.proc.stdin.write(json.dumps(message) + "\n")
        self.proc.stdin.flush()

    def _request(self, method, params):
        self.next_id += 1
        self._send({"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params})
        while True:
            line = self.proc.stdout.readline()
            if not line:
                raise ConcatError(f"Concat closed the connection; see {LOG}")
            message = json.loads(line)
            if message.get("id") == self.next_id:
                if "error" in message:
                    raise ConcatError(f"{method}: {message['error']}")
                return message["result"]

    def call(self, tool, **arguments):
        """Run one tool and return its JSON result (or the raw result for images)."""
        result = self._request("tools/call", {"name": tool, "arguments": arguments})
        content = result.get("content") or []
        if result.get("isError"):
            text = " ".join(c.get("text", "") for c in content)
            raise ConcatError(f"{tool}: {text[:800]}")
        if content and content[0].get("type") == "text":
            try:
                return json.loads(content[0]["text"])
            except json.JSONDecodeError:
                return content[0]["text"]
        return result

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=30)
        except Exception:
            self.proc.kill()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def fresh_project(cc, folder, video, rebuild=False):
    """Open the project empty, or make it. Stops if someone edited it by hand since the last build."""
    saved, built = folder / "concat.json", folder / "last-build.txt"
    if not saved.exists():
        cc.call("project_create", location=str(folder.parent), name=folder.name, video=video)
        return
    if not rebuild and built.exists() and saved.stat().st_mtime > float(built.read_text()) + 2:
        sys.exit(f"{folder} was changed in Concat after the last build, and building again would undo that.\n"
                 "Export your version from Concat, or add --rebuild to start over.")
    cc.call("project_open", path=str(folder))
    old = [c["id"] for c in cc.call("timeline_read", path=str(folder))["timeline"]["clips"]]
    if old:
        cc.call("clips_remove", path=str(folder), clipIds=old)


def save_project(cc, folder):
    cc.call("project_save", path=str(folder))
    (folder / "last-build.txt").write_text(str((folder / "concat.json").stat().st_mtime))


def export_video(cc, folder, target, quality=20):
    """Render the project to a video file, and wait for it."""
    began = time.time()
    job = cc.call("export_start", path=str(folder), output=str(target), crf=quality)["job"]
    while True:
        status = cc.call("export_wait", job=job, timeoutSeconds=600)
        if status.get("state") != "running":
            break
    if status.get("state") != "done":
        sys.exit(f"export failed: {status}")
    print(f"wrote {target} in {time.time() - began:.0f}s")
