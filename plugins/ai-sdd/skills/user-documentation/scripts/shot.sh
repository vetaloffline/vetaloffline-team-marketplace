#!/usr/bin/env bash
# shot.sh — one documentation screenshot from a doc-flow session, optionally with the click marker.
#
# Usage:
#   shot.sh <session> <out.png>                              full view: a desktop capture (wider than
#                                                            780px) is published at 780px, a phone
#                                                            capture (440px) as captured
#   shot.sh <session> <out.png> --mark <target> <label>      full view + red frame and badge <label>
#                                                            around <target> (the element the NEXT
#                                                            action operates on), then the marker is removed
#   shot.sh <session> <out.png> --crop <target>              element crop, published as captured
#                                                            (scaled down to 780px only when wider)
#
# <target> is what playwright-cli accepts: a snapshot ref (e21) or a unique locator
# (getByRole('button', { name: 'Save' })). <out.png> must be an absolute path.
# The marker is drawn by mark.js into the page itself, so it lands in the PNG at capture size and
# shrinks with it; nothing else on the page changes and the marker is cleared even when the capture
# fails. Resize: sips (macOS), else magick.
#
# Exit: 0 written; 1 failed (message on stderr, no file left at <out.png>); 2 usage.
set -uo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
usage() { grep "^#" "$0" | sed -n 2,18p; exit 2; }
[ $# -ge 2 ] || usage
SESSION=$1; OUT=$2; shift 2
MODE=full; TARGET=""; LABEL=""
case "${1:-}" in
    --mark) [ $# -eq 3 ] || usage; MODE=mark; TARGET=$2; LABEL=$3 ;;
    --crop) [ $# -eq 2 ] || usage; MODE=crop; TARGET=$2 ;;
    "") ;;
    *) usage ;;
esac
case "$OUT" in /*) ;; *) echo "ERROR: <out.png> must be an absolute path: $OUT" >&2; exit 1 ;; esac
command -v playwright-cli >/dev/null || { echo "ERROR: playwright-cli not installed" >&2; exit 1; }
mkdir -p "$(dirname "$OUT")" || { echo "ERROR: cannot create $(dirname "$OUT")" >&2; exit 1; }

# playwright-cli writes snapshot/console files into the current folder: run it from a temp one.
WORK=$(mktemp -d) || { echo "ERROR: cannot create a temp dir" >&2; exit 1; }
cd "$WORK" || exit 1
pw() { playwright-cli -s="$SESSION" "$@"; }
MARK_JS=$(cat "$D/mark.js") || { echo "ERROR: cannot read $D/mark.js" >&2; exit 1; }
clear_mark() { pw eval "() => ($MARK_JS)({ clear: true })" >/dev/null 2>&1 || true; }
fail() { rm -f "$OUT" "$TMP"; echo "ERROR: $1" >&2; exit 1; }
# playwright-cli reports a failed command as "### Error" on stdout with exit 0 — read both.
run() { local o; o=$(pw "$@" 2>&1); local rc=$?; if [ $rc -ne 0 ] || grep -q '^### Error' <<<"$o"; then
    echo "$o" | grep -v '^```' | sed -n '/### Error/,$p' | head -4 >&2; return 1; fi; }

TMP="${OUT%.png}.capture.png"
rm -f "$TMP"

resize_780() {  # $1 in, $2 out
    if command -v sips >/dev/null; then
        sips --resampleWidth 780 "$1" --out "$2" >/dev/null 2>&1 || fail "sips resize failed"
    elif command -v magick >/dev/null; then
        magick "$1" -resize 780x "$2" || fail "magick resize failed"
    else
        fail "neither sips nor magick is installed to resize to 780px"
    fi
}
png_width() { python3 -c 'import sys; d=open(sys.argv[1],"rb").read(24); print(int.from_bytes(d[16:20],"big"))' "$1"; }

trap 'cd /; rm -rf "$WORK"' EXIT
if [ "$MODE" = crop ]; then
    run screenshot "$TARGET" --filename "$TMP" || fail "element screenshot of $TARGET failed"
    [ -s "$TMP" ] || fail "no file written for $TARGET"
    # A crop is published as captured, unless the element is wider than the 780px budget.
    if [ "$(png_width "$TMP")" -gt 780 ]; then resize_780 "$TMP" "$OUT"; else mv -f "$TMP" "$OUT" || fail "cannot write $OUT"; fi
    rm -f "$TMP"
    exit 0
fi

trap 'clear_mark; cd /; rm -rf "$WORK"' EXIT
if [ "$MODE" = mark ]; then
    LABEL_JSON=$(printf '%s' "$LABEL" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))') \
        || fail "python3 is needed to quote the label"
    res=$(pw eval "(el) => ($MARK_JS)({ rect: el.getBoundingClientRect().toJSON(), label: $LABEL_JSON })" "$TARGET" 2>&1)
    if grep -q '^### Error' <<<"$res" || ! grep -q 'marked' <<<"$res"; then
        fail "cannot mark $TARGET: $(grep -v '^```' <<<"$res" | sed -n '/### Error/,$p' | sed -n 2p)"
    fi
fi
run screenshot --filename "$TMP" || fail "screenshot failed"
[ -s "$TMP" ] || fail "screenshot wrote no file"
clear_mark
if [ "$(png_width "$TMP")" -gt 780 ]; then resize_780 "$TMP" "$OUT"; else mv -f "$TMP" "$OUT" || fail "cannot write $OUT"; fi
rm -f "$TMP"
exit 0
