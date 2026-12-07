"""Wiedergabe auf dem Server (mpv/ffplay) mit Pause und Stopp.

Pause: bei mpv über dessen IPC-Socket, sonst (ffplay/eigener Befehl) über SIGSTOP/SIGCONT.
Bluetooth: einfach die Standard-Audioausgabe des PCs verwenden.
"""
import json
import os
import shlex
import shutil
import signal
import socket
import subprocess
import tempfile
import threading

_lock = threading.Lock()
_proc = None
_paused = False
_sock = os.path.join(tempfile.gettempdir(), f"weihnachtszauber-mpv-{os.getuid()}.sock")


def _command(setting, path):
    if setting and setting != "auto":
        return shlex.split(setting) + [str(path)]
    if shutil.which("mpv"):
        return ["mpv", "--no-video", "--really-quiet", f"--input-ipc-server={_sock}", str(path)]
    if shutil.which("ffplay"):
        return ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", str(path)]
    return None


def _running():
    return _proc is not None and _proc.poll() is None


def _ipc(cmd):
    """Schickt einen Befehl an mpv; True bei Erfolg."""
    try:
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(1)
            s.connect(_sock)
            s.sendall((json.dumps({"command": cmd}) + "\n").encode())
            s.recv(4096)
        return True
    except OSError:
        return False


def _kill():
    global _proc, _paused
    if _running():
        try:
            if _paused:
                _proc.send_signal(signal.SIGCONT)  # angehaltene Prozesse beenden erst nach SIGCONT
            _proc.terminate()
            _proc.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            _proc.kill()
    _proc, _paused = None, False
    try:
        os.unlink(_sock)
    except OSError:
        pass


def play(path, setting="auto"):
    """Startet die Wiedergabe und ersetzt einen laufenden Titel. True bei Erfolg."""
    global _proc, _paused
    cmd = _command(setting, path)
    if not cmd:
        return False
    with _lock:
        _kill()
        try:
            _proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            return False
        _paused = False
    return True


def stop():
    with _lock:
        _kill()


def pause(on=None):
    """Pause ein/aus (on=None schaltet um). Gibt den neuen Status zurück."""
    global _paused
    with _lock:
        if not _running():
            return "stopped"
        want = (not _paused) if on is None else bool(on)
        if want != _paused:
            if _proc.args and _proc.args[0] == "mpv" and _ipc(["set_property", "pause", want]):
                pass
            else:
                _proc.send_signal(signal.SIGSTOP if want else signal.SIGCONT)
            _paused = want
        return "paused" if _paused else "playing"


def status():
    with _lock:
        if not _running():
            return "stopped"
        return "paused" if _paused else "playing"
