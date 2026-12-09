#!/bin/bash
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is needed. Install it from python.org or run: xcode-select --install"
  read -p "Press return to close."
  exit 1
fi
python3 server.py
read -p "Press return to close."
