#!/usr/bin/env bash
# Confirm or install what one explainer mode needs, then print a pass/fail line per item.
#
# Usage: bash scripts/setup_env.sh video|technical|all
#
# Installs only what is missing. System packages need passwordless sudo and apt;
# without them the script reports the gap and continues. Python packages install
# with pip. manimpango has no Linux wheel, so it compiles against the Pango and
# Cairo headers; when the Python build was configured for clang and clang is
# absent, the script sets CC=gcc for that install. Exit 0 when every required
# item passes, 1 otherwise.
set -u
MODE="${1:-all}"
case "$MODE" in video|technical|all) ;; *) printf 'Usage: bash scripts/setup_env.sh video|technical|all\n' >&2; exit 2 ;; esac
HERE="$(cd "$(dirname "$0")" && pwd)"
fail=0
ok()   { printf 'PASS  %s\n' "$1"; }
bad()  { printf 'FAIL  %s\n' "$1"; fail=1; }
have() { command -v "$1" >/dev/null 2>&1; }
pyok() { python3 -c "import $1" >/dev/null 2>&1; }

apt_install() {  # apt_install pkg...
  if have apt-get && sudo -n true 2>/dev/null; then
    sudo apt-get update -qq >/dev/null 2>&1
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "$@" >/dev/null 2>&1
  fi
}

pip_install() {  # pip_install spec...
  local cc
  cc="$(python3 -c "import sysconfig; print((sysconfig.get_config_var('CC') or '').split()[0] if sysconfig.get_config_var('CC') else '')")"
  if [ -n "$cc" ] && ! have "$cc" && have gcc; then
    CC=gcc CXX=g++ pip install -q "$@" >/dev/null 2>&1
  else
    pip install -q "$@" >/dev/null 2>&1
  fi
}

if [ "$MODE" = video ] || [ "$MODE" = all ]; then
  have ffmpeg || apt_install ffmpeg
  have ffmpeg && ok "ffmpeg" || bad "ffmpeg (apt-get install ffmpeg)"
  if ! pkg-config --exists pangocairo 2>/dev/null; then apt_install libcairo2-dev libpango1.0-dev pkg-config python3-dev; fi
  pkg-config --exists pangocairo 2>/dev/null && ok "Cairo and Pango headers" || bad "Cairo and Pango headers (apt-get install libcairo2-dev libpango1.0-dev pkg-config python3-dev)"
  pyok manim || pip_install "manim==0.21.*"
  if pyok manim; then
    mv="$(python3 -c 'import manim; print(manim.__version__)')"
    case "$mv" in 0.21.*) ok "manim $mv" ;; *) bad "manim $mv found, 0.21.x is the only tested version (pip install \"manim==0.21.*\")" ;; esac
  else bad "manim==0.21.* (pip install; needs a C compiler and the headers above)"; fi
  if ! fc-list 2>/dev/null | grep -qi "PPLX Serif" || ! fc-list 2>/dev/null | grep -qi "PPLX Sans" || ! fc-list 2>/dev/null | grep -qi "PPLX Mono"; then
    pyok fontTools || pip_install fonttools brotli
    python3 "$HERE/install_fonts.py" >/dev/null 2>&1
  fi
  fc-list 2>/dev/null | grep -qi "PPLX Serif" && fc-list 2>/dev/null | grep -qi "PPLX Sans" && fc-list 2>/dev/null | grep -qi "PPLX Mono" && ok "PPLX fonts (Serif, Sans, Mono)" || bad "PPLX fonts (python scripts/install_fonts.py)"
  have latex && ok "latex (MathTex available)" || printf 'NOTE  latex absent: use title() with Unicode math\n'
  pyok faster_whisper || pip_install faster-whisper numpy
  pyok faster_whisper && ok "faster-whisper (align_narration.py; first run downloads the base.en model, about 145 MB)" || bad "faster-whisper (pip install faster-whisper numpy)"
fi

if [ "$MODE" = technical ] || [ "$MODE" = all ]; then
  for m in spacy bs4 lxml; do pyok "$m" || pip_install spacy beautifulsoup4 lxml; done
  pyok spacy && pyok bs4 && pyok lxml && ok "spacy, beautifulsoup4, lxml" || bad "spacy beautifulsoup4 lxml (pip install)"
  python3 -c "import spacy; spacy.load('en_core_web_sm')" >/dev/null 2>&1 || python3 -m spacy download en_core_web_sm >/dev/null 2>&1
  python3 -c "import spacy; spacy.load('en_core_web_sm')" >/dev/null 2>&1 && ok "spaCy model en_core_web_sm" || bad "spaCy model (python -m spacy download en_core_web_sm)"
  [ -f "$HERE/../assets/ste-dictionary.json" ] && ok "assets/ste-dictionary.json" || bad "assets/ste-dictionary.json missing (rebuild with build_ste_dictionary*.py)"
  pyok pymupdf && ok "pymupdf (PDF rebuild only)" || printf 'NOTE  pymupdf absent: needed only to rebuild the dictionary from a PDF\n'
  have chromium || python3 -c "import playwright" >/dev/null 2>&1 && ok "a browser for the page checks" || printf 'NOTE  no Chromium or Playwright found: use the browser tool for the page checks\n'
fi

exit $fail
