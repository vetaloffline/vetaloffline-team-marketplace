#!/usr/bin/env bash
# replay-screencast.sh — deterministic replay of a doc-flow action journal into a .webm.
#
# Usage:
#   replay-screencast.sh <journal.jsonl> <out.webm> <auth-state.json> <base-url> [start-url]
#
# Replays the closed action dictionary (goto/click/fill/select/press/hover/check/uncheck)
# through `playwright-cli run-code` — Playwright's auto-wait comes for free and no fluent
# grammar is passed as CLI arguments. Screenshot journal entries are skipped (no chapter cards: they
# blur the screen).
# What the viewer sees (overlay.js): the step's `caption` from the journal — what we are doing, in the
# guide's language — as a banner across the top of the app (moved to the bottom while the element
# acted on sits under it), kept until the next step's caption; a mouse cursor that travels to each
# element and clicks; `fill` is typed character by character. OVERLAY=0 turns banner and cursor off.
# PACE (env, default 0.7s) is a purely visual pause between actions; END_HOLD (default 1.5s) keeps
# the final screen before the recording stops. Actions marked "aside": true (the error states the walk
# checks for the Troubleshooting section) are skipped: the video shows only the happy path.
# MARK (env, default 1) flashes the click marker of mark.js — red frame + the action's `step` number
# from the journal — on the element for MARK_MS (default 900) ms before each element action, so a
# viewer sees where the click goes; MARK=0 records without it.
# VIEWPORT (env, WxH, default 1280x800) and DEVICE (env, a playwright device name such as
# "iPhone 16 Pro Max", default none = desktop) must be the walk's — the manifest's `viewport` —
# so the video looks like the screenshots; the video is recorded at VIEWPORT (video-start --size).
# Cleanup: journal actions with "cleanup": true undo what the flow created (delete the test record
# through the UI). They are never recorded: they run once BEFORE video-start (removing what an
# earlier walk or replay left, so a «create» flow does not hit its own duplicate; stops quietly at
# the first step that finds nothing) and once AFTER video-stop (a failure there is a warning — the
# record is left — not a failed video). Each cleanup action waits at most 5 s for its element.
# playwright-cli writes snapshot/console files into the current folder, so the script runs it from
# its own temp folder; relative paths in the arguments are resolved first.
#
# Known limits (documented, accepted):
#   - DB state at replay time differs from the original walk — a mutating flow will create
#     one more record. Fine for a screencast; warn the user before replaying mutators.
#   - Video size follows the viewport (VIEWPORT).
#
# Exit: 0 video written, every step replayed; 3 some steps failed;
# 1 journal invalid, setup failed or no step replayed; 2 usage.
# A skipped journal action counts as a failed step. A step replayed through its css fallback, a
# failed cleanup, or a browser that does not close after video-stop does not:
# exit 0 then prints "OK with warnings:" naming each, instead of "OK:". Recording goes to <out>.part.webm and only exit 0 moves it to
# <out.webm>; on 1 or 3 the partial file is deleted and an earlier <out.webm> is left as it was.
# Tests: scripts/test-replay-screencast.sh.

set -uo pipefail

if [ $# -lt 4 ]; then
    grep '^#' "$0" | head -20; exit 2
fi

JOURNAL=$1; OUT=$2; AUTH=$3; BASE_URL=${4%/}; START_URL=${5:-}
abspath() { case "$1" in /*) printf '%s' "$1" ;; *) printf '%s/%s' "$PWD" "$1" ;; esac; }
JOURNAL=$(abspath "$JOURNAL"); OUT=$(abspath "$OUT"); AUTH=$(abspath "$AUTH")
# A path-only start URL or journal `goto` (`/categories`, as the manifest writes them) is opened
# against the base URL; page.goto alone would read `/categories` as a host name.
case "$START_URL" in /*) START_URL="$BASE_URL$START_URL" ;; esac
PACE=${PACE:-0.7}
VIEWPORT=${VIEWPORT:-1280x800}
DEVICE=${DEVICE:-}
case "$VIEWPORT" in [1-9]*x[1-9]*) VW=${VIEWPORT%x*}; VH=${VIEWPORT#*x} ;; *) echo "ERROR: VIEWPORT must be WxH, e.g. 440x956" >&2; exit 2 ;; esac
case "$VW$VH" in *[!0-9]*) echo "ERROR: VIEWPORT must be WxH, e.g. 440x956" >&2; exit 2 ;; esac
MARK=${MARK:-1}
OVERLAY=${OVERLAY:-1}
END_HOLD=${END_HOLD:-1.5}
MARK_MS=${MARK_MS:-900}
case "$MARK_MS" in ''|*[!0-9]*) echo "ERROR: MARK_MS must be a whole number of milliseconds" >&2; exit 2 ;; esac
D="$(cd "$(dirname "$0")" && pwd)"
# Session names must stay SHORT: the CLI daemon listens on a unix socket whose path includes
# the session name, and macOS caps socket paths at ~104 bytes ("listen EINVAL" = over budget).
# A slug-derived name can blow that budget, so the session is a short slug checksum.
SLUG=$(basename "$JOURNAL" .jsonl)
SESSION="rp-$(printf '%s' "$SLUG" | cksum | awk '{print $1}')"

command -v playwright-cli >/dev/null || { echo "ERROR: playwright-cli not installed" >&2; exit 1; }
command -v python3 >/dev/null || { echo "ERROR: python3 not installed" >&2; exit 1; }
[ -f "$JOURNAL" ] || { echo "ERROR: journal not found: $JOURNAL" >&2; exit 1; }

pw() { playwright-cli -s="$SESSION" "$@"; }
abort() { echo "ERROR: $1" >&2; exit 1; }

PART="${OUT%.webm}.part.webm"
WORKDIR=$(mktemp -d) || abort "cannot create a temp dir"
trap 'pw close >/dev/null 2>&1 || true; cd /; rm -rf "$WORKDIR"; rm -f "$PART"' EXIT

# --- compile the journal into numbered run-code snippets -------------------------------
python3 - "$JOURNAL" "$WORKDIR" "$MARK" "$MARK_MS" "$D/mark.js" "$BASE_URL" "$OVERLAY" "$D/overlay.js" <<'PY' > "$WORKDIR/cmds.tsv" || abort "cannot compile journal $JOURNAL (see above); nothing replayed"
import json, sys
from pathlib import Path

journal, workdir = sys.argv[1], Path(sys.argv[2])
use_mark, mark_ms = sys.argv[3] != "0", int(sys.argv[4])
mark_js = Path(sys.argv[5]).read_text(encoding="utf-8") if use_mark else ""
base_url = sys.argv[6]
use_overlay = sys.argv[7] != "0"
overlay_js = Path(sys.argv[8]).read_text(encoding="utf-8").strip() if use_overlay else ""
METHODS = {"click": "click()", "hover": "hover()", "check": "check()", "uncheck": "uncheck()"}

def sel(entry, lineno):
    """Primary selector expression from the fluent locator, fallback from css."""
    for k in ("locator", "css"):
        if entry.get(k) is not None and not isinstance(entry[k], str):
            fail(lineno, f"{k} must be a string")
    loc = (entry.get("locator") or "").strip()
    css = (entry.get("css") or "").strip()
    primary = f"page.{loc}" if loc.startswith(("getBy", "locator(")) else None
    fallback = f"page.locator({json.dumps(css)})" if css else None
    return primary or fallback, fallback if primary else None

def fail(lineno, msg):
    print(f"ERROR: journal line {lineno}: {msg}", file=sys.stderr)
    sys.exit(1)

def need(e, lineno, *keys):
    """The first of keys present as a string; an explicit "" is valid."""
    for k in keys:
        if isinstance(e.get(k), str):
            return e[k]
    fail(lineno, f"{e.get('action')} needs {' or '.join(keys)}")

def caption_js(caption, avoid="null", step=None):
    if not use_overlay:
        return ""
    st = json.dumps(str(step)) if isinstance(step, (int, str)) and str(step) != "" else "null"
    return (f"await page.evaluate({overlay_js}, {{ op: 'caption', text: {json.dumps(caption, ensure_ascii=False)}, "
            f"step: {st}, avoid: {avoid} }}); await page.waitForTimeout(350); ")

def action_js(target, method, label, caption, typed=None, label_raw=None):
    """One element action: caption, the cursor travels to the element, the numbered frame flashes,
    a click ring, then the action — `fill` typed character by character so the viewer sees it."""
    act = (f"await l.fill(''); await l.pressSequentially({json.dumps(typed, ensure_ascii=False)}, {{ delay: 45 }}); "
           if typed is not None and use_overlay else f"await l.{method}; ")
    if not use_mark and not use_overlay:
        return f"async page => {{ const l = {target}; {act}}}"
    js = ["async page => { ", f"const l = {target}; ", "await l.scrollIntoViewIfNeeded(); ",
          "const b = await l.boundingBox(); ", caption_js(caption, "b", label_raw)]
    js.append("if (b) { ")
    if use_overlay:
        js.append(f"await page.evaluate({overlay_js}, {{ op: 'cursor', x: b.x + b.width / 2, y: b.y + b.height / 2, ms: 650 }}); "
                  "await page.waitForTimeout(700); ")
    if use_mark:
        js.append(f"await page.evaluate({mark_js.strip()}, {{ rect: b, label: {label} }}); "
                  f"await page.waitForTimeout({mark_ms}); "
                  f"await page.evaluate({mark_js.strip()}, {{ clear: true }}); ")
    if use_overlay:
        js.append(f"await page.evaluate({overlay_js}, {{ op: 'click' }}); await page.waitForTimeout(220); ")
    js.append("} ")
    js.append(act)
    js.append("}")
    return "".join(js)

def page_js(body, caption, step=None):
    """A page-level action (goto, a key press): the caption before it, and again after a load."""
    c = caption_js(caption, "null", step)
    return f"async page => {{ {c}{body} {c}}}"

def compile_journal():
    n = 0
    step, caption = None, None
    for lineno, line in enumerate(open(journal, encoding="utf-8"), 1):
        line = line.strip()
        if not line:
            continue
        try:
            e = json.loads(line)
        except json.JSONDecodeError as err:
            fail(lineno, f"invalid JSON ({err.msg})")
        if not isinstance(e, dict):
            fail(lineno, "not a JSON object")
        a = e.get("action")
        n += 1
        tag = f"{n:04d}"
        if a == "screenshot" or e.get("aside") is True:
            continue  # asides (error checks for Troubleshooting) are documented, never in the video
        if e.get("cleanup") is not True:
            # A step's caption holds for its later actions; a new step without one clears it.
            if e.get("step") != step:
                step, caption = e.get("step"), None
            if isinstance(e.get("caption"), str) and e["caption"].strip():
                caption = e["caption"].strip()
        if a == "goto" and e.get("cleanup") is True:
            url = need(e, lineno, 'url')
            url = base_url + url if url.startswith("/") else url
            (workdir / f"{tag}.js").write_text(f"async page => {{ await page.goto({json.dumps(url)}); }}", encoding="utf-8")
            print(f"CLEAN\t{tag}\t-")
            continue
        if a == "goto":
            url = need(e, lineno, 'url')
            if url.startswith("/"):
                url = base_url + url
            js = page_js(f"await page.goto({json.dumps(url)});", caption, step)
            (workdir / f"{tag}.js").write_text(js, encoding="utf-8")
            print(f"CODE\t{tag}\t-")
            continue
        if a == "press" and not (e.get("locator") or e.get("css")):
            key = need(e, lineno, "value", "key")
            js = page_js(f"await page.keyboard.press({json.dumps(key)});", caption, step)
            (workdir / f"{tag}.js").write_text(js, encoding="utf-8")
            print(f"CODE\t{tag}\t-")
            continue

        cleanup = e.get("cleanup") is True
        if a in METHODS:
            method = METHODS[a]
        elif a == "fill":
            method = f"fill({json.dumps(need(e, lineno, 'value'))})"
        elif a == "select":
            method = f"selectOption({json.dumps(need(e, lineno, 'value'))})"
        elif a == "press":
            method = f"press({json.dumps(need(e, lineno, 'value', 'key'))})"
        else:
            (workdir / f"{tag}.note").write_text(line, encoding="utf-8")
            print(f"SKIP\t{tag}")
            continue

        primary, fallback = sel(e, lineno)
        if primary is None:
            (workdir / f"{tag}.note").write_text(line, encoding="utf-8")
            print(f"SKIP\t{tag}")
            continue
        if cleanup:
            # Not recorded, no marker, short wait: the element may legitimately be absent.
            m = method[:-1] + (", " if not method.endswith("()") else "") + "{ timeout: 5000 })"
            (workdir / f"{tag}.js").write_text(f"async page => {{ await {primary or fallback}.{m}; }}", encoding="utf-8")
            print(f"CLEAN\t{tag}\t-")
            continue
        label = e.get("step")
        label = json.dumps(str(label)) if isinstance(label, (int, str)) and str(label) != "" else "null"
        typed = e.get("value") if a == "fill" else None
        (workdir / f"{tag}.js").write_text(action_js(primary, method, label, caption, typed, e.get("step")), encoding="utf-8")
        if fallback:
            (workdir / f"{tag}.fb.js").write_text(action_js(fallback, method, label, caption, typed, e.get("step")), encoding="utf-8")
            print(f"CODE\t{tag}\tfb")
        else:
            print(f"CODE\t{tag}\t-")

try:
    compile_journal()
except UnicodeDecodeError:
    print("ERROR: the journal is not UTF-8 text", file=sys.stderr)
    sys.exit(1)
except Exception as err:
    print(f"ERROR: cannot compile the journal: {type(err).__name__}: {err}", file=sys.stderr)
    sys.exit(1)
PY

# --- drive the browser ------------------------------------------------------------------
cd "$WORKDIR" || abort "cannot enter the temp dir"
cleanup_pass() {  # $1 = pre | post; echoes the number of cleanup steps that failed
    local n=0
    while IFS=$'\t' read -r type tag _; do
        [ "$type" = CLEAN ] || continue
        if ! err=$(pw run-code "$(cat "$WORKDIR/$tag.js")" 2>&1); then
            if [ "$1" = post ]; then
                # playwright-cli prints the reason under "### Error" on stdout
                err=$(printf '%s\n' "$err" | grep -A1 '^### Error' | sed -n 2p | cut -c1-160)
                echo "WARN: cleanup step $tag failed, the flow's test data may be left: ${err:-no message}" >&2
                n=$((n + 1))
            fi
            break
        fi
    done < "$WORKDIR/cmds.tsv"
    echo "$n"
}
if [ -n "$DEVICE" ]; then
    pw open "$BASE_URL" --device "$DEVICE" || { echo "ERROR: cannot open $BASE_URL as $DEVICE" >&2; exit 1; }
else
    pw open "$BASE_URL"    || { echo "ERROR: cannot open $BASE_URL" >&2; exit 1; }
fi
pw resize "$VW" "$VH"     || abort "resize to ${VW}x${VH} failed"
if [ -f "$AUTH" ]; then
    pw state-load "$AUTH"  || abort "cannot load auth state $AUTH"
else
    echo "WARN: no auth state at $AUTH — replaying signed out" >&2
fi
if [ -n "$START_URL" ]; then
    pw goto "$START_URL"   || abort "cannot open $START_URL"
fi
mkdir -p "$(dirname "$OUT")"
rm -f "$PART"
cleanup_pass pre >/dev/null
if [ -n "$START_URL" ]; then pw goto "$START_URL" >/dev/null 2>&1 || true; fi
pw video-start "$PART" --size "${VW}x${VH}" || abort "video-start failed"

FAILED=0
REPLAYED=0
FELL_BACK=0
while IFS=$'\t' read -r type tag flag; do
    case "$type" in
        CODE)
            if ! err=$(pw run-code "$(cat "$WORKDIR/$tag.js")" 2>&1 >/dev/null); then
                if [ "$flag" = "fb" ] && pw run-code "$(cat "$WORKDIR/$tag.fb.js")" >/dev/null 2>&1; then
                    echo "WARN: step $tag replayed through its css fallback: ${err%%$'\n'*}" >&2
                    REPLAYED=$((REPLAYED + 1))
                    FELL_BACK=$((FELL_BACK + 1))
                else
                    echo "WARN: step $tag failed: $(cat "$WORKDIR/$tag.js")" >&2
                    echo "      ${err%%$'\n'*}" >&2
                    FAILED=$((FAILED + 1))
                fi
            else
                REPLAYED=$((REPLAYED + 1))
            fi
            sleep "$PACE"
            ;;
        SKIP)
            echo "WARN: unreplayable journal line skipped: $(cat "$WORKDIR/$tag.note")" >&2
            FAILED=$((FAILED + 1))
            ;;
    esac
done < "$WORKDIR/cmds.tsv"

discard() { rm -f "$PART"; echo "ERROR: $1; partial video deleted, $OUT not changed" >&2; exit "${2:-1}"; }

sleep "$END_HOLD"
pw video-stop || discard "video-stop failed"
CLEAN_FAILED=$(cleanup_pass post)
NOT_CLOSED=0
pw close || { echo "WARN: browser close failed after the video was stopped" >&2; NOT_CLOSED=1; }

if [ "$REPLAYED" -eq 0 ]; then
    discard "no journal step was replayed ($FAILED failed)"
fi
[ -s "$PART" ] || discard "video-stop wrote no video, or an empty one"
[ "$FAILED" -eq 0 ] || discard "INCOMPLETE: $FAILED failed or skipped step(s)" 3
mv -f "$PART" "$OUT" || discard "cannot move the video to $OUT"
SIZE=$(du -h "$OUT" | cut -f1)
NOTES=""
[ "$FELL_BACK" -gt 0 ] && NOTES="$NOTES; $FELL_BACK step(s) replayed through the css fallback"
[ "$NOT_CLOSED" -eq 1 ] && NOTES="$NOTES; browser did not close after video-stop"
[ "${CLEAN_FAILED:-0}" -gt 0 ] && NOTES="$NOTES; cleanup incomplete — the flow's test data is left"
if [ -n "$NOTES" ]; then
    echo "OK with warnings: $OUT ($SIZE) — every step replayed$NOTES"
else
    echo "OK: $OUT ($SIZE) — every step replayed"
fi
exit 0
