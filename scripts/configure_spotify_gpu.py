#!/usr/bin/env python3
"""Configure software rendering for spotify-launcher, preserving TOML settings."""
import copy
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import tomllib

FLAG = '--disable-gpu'


def updated(text):
    before = tomllib.loads(text)
    spotify = before.get('spotify', {})
    if not isinstance(spotify, dict):
        raise ValueError('spotify is not a TOML table')
    args = spotify.get('extra_arguments', [])
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        raise ValueError('extra_arguments is not a string array')
    if FLAG in args:
        return text
    if '--enable-gpu' in args:
        raise ValueError('explicit --enable-gpu conflicts; review configuration manually')
    expected = copy.deepcopy(before)
    expected.setdefault('spotify', {})['extra_arguments'] = [FLAG] + args
    # Try only small textual edits, then verify the entire parsed TOML is unchanged
    # except for the intended argument. Unfamiliar syntax fails without a write.
    candidates = []
    if 'extra_arguments' in spotify:
        for m in re.finditer(r'''(?m)^[ \t]*(?:extra_arguments|"extra_arguments"|'extra_arguments')[ \t]*=[ \t]*\[''', text):
            i = m.end()
            candidates.append(text[:i] + '"--disable-gpu"' + (', ' if args else '') + text[i:])
    elif 'spotify' in before:
        for m in re.finditer(r'''(?m)^[ \t]*\[(?:spotify|"spotify"|'spotify')\][ \t]*(?:#[^\r\n]*)?(?:\r?\n|$)''', text):
            i = m.end()
            nl = '\r\n' if '\r\n' in text else '\n'
            candidates.append(text[:i] + ('' if text[:i].endswith('\n') else nl) + 'extra_arguments = ["--disable-gpu"]' + nl + text[i:])
    else:
        candidates.append(text + ('\n' if text and not text.endswith('\n') else '') + '\n[spotify]\nextra_arguments = ["--disable-gpu"]\n')
    for candidate in candidates:
        try:
            if tomllib.loads(candidate) == expected:
                return candidate
        except tomllib.TOMLDecodeError:
            pass
    raise ValueError('cannot safely edit this TOML layout; no configuration changed')


def configure(config, system, state):
    if config.is_symlink():
        raise ValueError(f'configuration is a symlink; review manually: {config}')
    exists = config.exists()
    mode = 0o600
    if exists:
        info = config.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
            raise ValueError('expected owner-owned regular user configuration')
        mode = stat.S_IMODE(info.st_mode) & 0o777
    original = config.read_bytes() if exists else system.read_bytes() if system.exists() else b''
    text = original.decode('utf-8')
    result = updated(text)
    if result == text:
        print('Spotify software rendering already configured; nothing changed.')
        return None
    config.parent.mkdir(parents=True, exist_ok=True)
    state.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix='spotify-gpu-', dir=state))
    if exists:
        (backup / 'spotify-launcher.conf.before').write_bytes(original)
        (backup / 'spotify-launcher.conf.before').chmod(mode)
    else:
        (backup / 'user-config-was-absent').touch()
    (backup / 'spotify-launcher.conf.after').write_bytes(result.encode('utf-8'))
    (backup / 'spotify-launcher.conf.after').chmod(0o600)
    fd, name = tempfile.mkstemp(prefix='.spotify-launcher-', dir=config.parent)
    try:
        with os.fdopen(fd, 'wb') as out:
            out.write(result.encode('utf-8'))
            out.flush()
            os.fsync(out.fileno())
        os.chmod(name, mode)
        if config.is_symlink() or config.exists() != exists or (exists and config.read_bytes() != original):
            raise ValueError('configuration changed concurrently; refusing replacement')
        os.replace(name, config)
    finally:
        if os.path.exists(name):
            os.unlink(name)
    print(f'Software rendering configured: {config}')
    print(f'Backup: {backup}')
    print('Takes effect on next Spotify launch; applies to all launches through spotify-launcher for this user.')
    return backup


def main():
    if len(sys.argv) != 1:
        raise ValueError('this helper takes no arguments')
    home = Path.home()
    config = Path(os.environ.get('XDG_CONFIG_HOME') or home / '.config') / 'spotify-launcher.conf'
    state = Path(os.environ.get('XDG_STATE_HOME') or home / '.local/state') / 'track-mirror' / 'backups'
    configure(config, Path('/etc/spotify-launcher.conf'), state)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f'Track Mirror GPU configuration: {exc}')
