#!/bin/sh
# The same command as vid.cmd, for Git Bash (which Claude Code uses). Type: ./vid.sh
here="$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)"
export PYTHONUTF8=1 HF_HUB_DISABLE_XET=1 HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_DISABLE_SYMLINKS_WARNING=1
python="$here/.venv/Scripts/python.exe"
if [ -x "$python" ]; then
  exec "$python" "$here/scripts/vid.py" "$@"
fi
if [ "$1" = "doctor" ] && command -v py >/dev/null 2>&1; then
  exec py -3 "$here/scripts/doctor.py"
fi
echo "The toolkit is not set up yet. In PowerShell, run: .\\setup.cmd"
exit 1
