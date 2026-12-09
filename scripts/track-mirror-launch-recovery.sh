#!/usr/bin/env bash
set -euo pipefail

if ! command -v spotify-launcher >/dev/null 2>&1; then
  printf 'Track Mirror: spotify-launcher was not found in PATH.\n' >&2
  exit 1
fi

remote_server="${TRACK_MIRROR_REMOTE_SERVER:-$HOME/.local/libexec/track-mirror/track-mirror-remote-server.py}"
state_dir="${XDG_STATE_HOME:-$HOME/.local/state}/track-mirror"
pid_file="$state_dir/remote-server.pid"
remote_log="$state_dir/remote-server.log"

start_remote_server() {
  [[ -f "$remote_server" ]] || return 0
  command -v python3 >/dev/null 2>&1 || return 0

  if [[ -f "$pid_file" ]]; then
    remote_pid="$(cat "$pid_file" 2>/dev/null || true)"
    if [[ "$remote_pid" =~ ^[0-9]+$ ]] && kill -0 "$remote_pid" 2>/dev/null; then
      return 0
    fi
  fi

  mkdir -p "$state_dir"
  nohup python3 "$remote_server" --quiet >>"$remote_log" 2>&1 </dev/null &
}

# Track Mirror startup recovery v1. No background watchdog.
recovery_log="$state_dir/startup-recovery.log"
mkdir -p "$state_dir"
recovery_note() {
  printf '%s %s\n' "$(date -Is)" "$*" >> "$recovery_log"
}
recovery_fail() {
  recovery_note "$*"
  printf 'Track Mirror: %s\nSee %s\n' "$*" "$recovery_log" >&2
  if command -v notify-send >/dev/null 2>&1; then
    notify-send 'Track Mirror startup recovery' "$*" 2>/dev/null || true
  fi
  exit 1
}
spotify_running() { pgrep -u "$(id -u)" -x spotify >/dev/null 2>&1; }

# Return 0: verified injection; 10: stock; 11: known unpacked but missing/stale
# extensions; 12: unknown or incomplete installation. No file modifications.
check_injection() {
  python3 - <<'PY_CHECK'
import configparser, os, sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
class Scripts(HTMLParser):
    def __init__(self):
        super().__init__(); self.sources = set()
    def handle_starttag(self, tag, attrs):
        if tag == 'script':
            src = dict(attrs).get('src')
            if src:
                path = urlsplit(src).path.lstrip('/')
                self.sources.add(path.removeprefix('./'))
def stop(message, code):
    print(message); sys.exit(code)
try:
    home = Path.home()
    cfg = Path(os.environ.get('XDG_CONFIG_HOME') or home / '.config') / 'spicetify'
    p = configparser.ConfigParser(interpolation=None, strict=False)
    with (cfg / 'config-xpui.ini').open(encoding='utf-8-sig') as f: p.read_file(f)
    path = p.get('Setting', 'spotify_path', fallback='').strip()
    if not path or not Path(path).is_absolute(): stop('Unknown Spotify installation path.', 12)
    apps = Path(path) / 'Apps'
    enabled = {v.strip() for section in p.sections() for v in p.get(section, 'extensions', fallback='').split('|') if v.strip()}
    required = {'track-mirror-friend-activity.js', 'track-mirror-dom-uri-probe.js', 'track-mirror-playback.js'}
    names = {v for v in enabled if v.startswith('track-mirror-') and v.endswith('.js') and '/' not in v and '\\' not in v}
    if not required <= names: stop('Required Track Mirror extensions are not enabled; configuration left untouched.', 12)
    for name in names:
        if not (cfg / 'Extensions' / name).is_file(): stop('Missing configured source extension: ' + name, 12)
    xpui = apps / 'xpui'
    spa = apps / 'xpui.spa'
    if spa.is_file() and not xpui.exists(): stop('Stock Spotify detected.', 10)
    index = xpui / 'index.html'
    if not index.is_file() or spa.exists(): stop('Unrecognized/mixed Spotify app layout; no automatic repair.', 12)
    parser = Scripts(); parser.feed(index.read_text(encoding='utf-8'))
    if (not any(s.endswith('spicetifyWrapper.js') for s in parser.sources)
            or not (xpui / 'helper/spicetifyWrapper.js').is_file()):
        stop('Unpacked Spotify without a recognized Spicetify wrapper; no automatic repair.', 12)
    for name in sorted(names):
        installed = xpui / 'extensions' / name
        if ('extensions/' + name not in parser.sources or not installed.is_file()
                or installed.read_bytes() != (cfg / 'Extensions' / name).read_bytes()):
            stop('Track Mirror injection missing or differs: ' + name, 11)
    stop('All enabled Track Mirror extensions are injected.', 0)
except Exception as exc:
    stop('Cannot safely identify Spotify state: ' + str(exc), 12)
PY_CHECK
}

prepare_spotify() {
  command -v python3 >/dev/null 2>&1 || recovery_fail 'Python 3 is required for startup recovery.'
  command -v flock >/dev/null 2>&1 || recovery_fail 'flock is required for safe startup recovery.'
  command -v pgrep >/dev/null 2>&1 || recovery_fail 'pgrep is required for safe startup recovery.'
  exec 9>"$state_dir/startup-recovery.lock"
  flock -n 9 || recovery_fail 'Another Track Mirror startup is already preparing Spotify.'
  # Never update or patch the app on disk while a Spotify process is running.
  if spotify_running; then
    recovery_note 'Spotify already running: no update or repair.'
    return 0
  fi
  local help spicetify_bin result code=0 update_ok=1
  help="$(spotify-launcher --help 2>&1)" || recovery_fail 'Cannot inspect spotify-launcher options.'
  [[ "$help" == *--no-exec* && "$help" == *--skip-update* ]] || recovery_fail 'spotify-launcher lacks required startup options; no repair attempted.'
  # Keep the usual launcher update cadence, but do not open Spotify yet.
  if ! spotify-launcher --no-exec >> "$recovery_log" 2>&1 </dev/null; then
    update_ok=0
    recovery_note 'Normal update check failed; will use existing installation only if verified healthy.'
  fi
  if spotify_running; then
    recovery_note 'Spotify started externally during update check; no repair attempted.'
    return 0
  fi
  result="$(check_injection)" || code=$?
  recovery_note "$result"
  [[ "$code" == 0 ]] && return 0
  [[ "$update_ok" == 1 ]] || recovery_fail 'Update check failed and Track Mirror injection is not verified. No automatic repair attempted.'
  [[ "$code" == 10 || "$code" == 11 ]] || recovery_fail "$result"
  spicetify_bin="$(command -v spicetify || true)"
  if [[ -z "$spicetify_bin" && -x "$HOME/.spicetify/spicetify" ]]; then spicetify_bin="$HOME/.spicetify/spicetify"; fi
  [[ -n "$spicetify_bin" ]] || recovery_fail 'Spicetify is not installed or not on PATH.'
  if spotify_running; then recovery_fail 'Spotify started during preparation; close it and try Track Mirror again.'; fi
  if [[ "$code" == 10 ]]; then
    recovery_note 'Reapplying after stock-client detection: spicetify backup apply --no-restart.'
    "$spicetify_bin" backup apply --no-restart >> "$recovery_log" 2>&1 </dev/null || recovery_fail 'Spicetify backup/apply failed; no automatic retry.'
  else
    recovery_note 'Repairing missing/stale injection: spicetify apply --no-restart.'
    "$spicetify_bin" apply --no-restart >> "$recovery_log" 2>&1 </dev/null || recovery_fail 'Spicetify apply failed; no automatic retry.'
  fi
  code=0
  result="$(check_injection)" || code=$?
  recovery_note "$result"
  [[ "$code" == 0 ]] || recovery_fail 'Track Mirror injection could not be verified after repair; no automatic retry.'
  if command -v notify-send >/dev/null 2>&1; then
    notify-send 'Track Mirror' 'Spotify integration restored.' 2>/dev/null || true
  fi
}

prepare_spotify
# Release the preparation lock before starting the normal foreground client.
# No second update check may overwrite the just-repaired integration.
exec 9>&-
start_remote_server
exec spotify-launcher --skip-update "$@"
