#!/bin/bash
# Qoblan Montaj — bult ortalıǵın sazlaw (Claude Code → Orta → Sazlaw skripti: bash setup.sh || true)
if command -v apt-get >/dev/null 2>&1; then
  apt-get update -qq && apt-get install -y -qq ffmpeg fonts-dejavu fonts-ebgaramond python3-venv python3-pip >/dev/null 2>&1 || true
fi
python3 .claude/skills/qoblan-montaj/engine/qm.py setup || true
