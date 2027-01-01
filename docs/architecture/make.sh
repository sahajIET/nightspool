#!/bin/bash
# make.sh : prints book.html as docs/nightspool-architecture.pdf. Needs Google Chrome. The text of the PDF is the text of book.html, nothing else.
cd "$(dirname "$0")" || exit 1
CHROME="${STUDIO_CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"; T=$(mktemp -d)
"$CHROME" --headless=new --disable-gpu --no-first-run --user-data-dir="$T" --allow-file-access-from-files --no-pdf-header-footer --generate-pdf-document-outline --virtual-time-budget=4000 --print-to-pdf="$PWD/../nightspool-architecture.pdf" "file://$PWD/book.html" 2>/dev/null
rm -rf "$T"; ls -l ../nightspool-architecture.pdf
