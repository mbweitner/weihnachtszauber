"""Wiedergabe auf dem Server (mpv/ffplay). Bluetooth: einfach Standard-Audioausgabe des PCs verwenden."""
import shlex
import shutil
import subprocess

_proc = None


def _command(setting, path):
    if setting and setting != "auto":
        return shlex.split(setting) + [str(path)]
    if shutil.which("mpv"):
        return ["mpv", "--no-video", "--really-quiet", str(path)]
    if shutil.which("ffplay"):
        return ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", str(path)]
    return None


def play(path, setting="auto"):
    """Startet die Wiedergabe; ein laufender Ton wird abgebrochen. True bei Erfolg."""
    global _proc
    cmd = _command(setting, path)
    if not cmd:
        return False
    stop()
    try:
        _proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    return True


def stop():
    global _proc
    if _proc and _proc.poll() is None:
        _proc.terminate()
    _proc = None
