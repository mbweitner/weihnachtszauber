#!/usr/bin/env bash
# Startet die Zauberstab-Brücke (legt beim ersten Mal eine eigene Python-Umgebung an).
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt || exit 1
exec .venv/bin/python zauberstab_bruecke.py "$@"
