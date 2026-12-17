#!/bin/sh
# Build on each target OS/architecture. Never copy a developer's home, settings or credentials into the bundle.
set -eu
cd "$(dirname "$0")/../.."
uv run --with pyinstaller pyinstaller --noconfirm --clean --onedir --name otto \
  --distpath desktop/runtime --workpath desktop/.pyinstaller --specpath desktop/.pyinstaller \
  --collect-all otto --collect-all anthropic --collect-all prompt_toolkit --collect-all rich \
  --hidden-import otto.terminal_child --hidden-import otto.__main__ desktop/bundle_entry.py
OTTO_HOME="$(mktemp -d)" desktop/runtime/otto/otto --version
