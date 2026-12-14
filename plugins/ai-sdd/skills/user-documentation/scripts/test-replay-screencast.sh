#!/usr/bin/env bash
# Tests for replay-screencast.sh against a stub playwright-cli: exit code, message, and what is
# left at the output path. The stub fails the command named in FAIL_CMD, and a run-code whose code
# contains FAIL_CODE; with NO_VIDEO=1 its
# video-stop succeeds but writes nothing; with FAIL_MV=1 the mv on PATH fails.
# Run: bash scripts/test-replay-screencast.sh
# Needs: python3; without it the suite prints SKIPPED and exits 0.
D="$(cd "$(dirname "$0")" && pwd)"
S="$D/replay-screencast.sh"
command -v python3 >/dev/null || { echo "replay-screencast: SKIPPED, python3 not installed"; exit 0; }
T=$(mktemp -d) || { echo "cannot create a temp dir" >&2; exit 1; }
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/bin"
cat > "$T/bin/playwright-cli" <<'EOF'
#!/usr/bin/env bash
shift; cmd=$1
[ "$cmd" = "$FAIL_CMD" ] && { echo "Error: stub $cmd failed" >&2; exit 1; }
[ "$cmd" = run-code ] && [ -n "$FAIL_CODE" ] && [[ "$2" == *"$FAIL_CODE"* ]] && { echo "Error: stub locator failed" >&2; exit 1; }
[ "$cmd" = video-start ] && printf '%s' "$2" > "$STATE"
[ "$cmd" = video-stop ] && [ -z "$NO_VIDEO" ] && echo new > "$(cat "$STATE")"
exit 0
EOF
REAL_MV=$(command -v mv)
cat > "$T/bin/mv" <<EOF
#!/usr/bin/env bash
[ -n "\$FAIL_MV" ] && { echo "mv: stub failure" >&2; exit 1; }
exec "$REAL_MV" "\$@"
EOF
chmod +x "$T/bin/playwright-cli" "$T/bin/mv"
echo '{}' > "$T/auth.json"

pass=0; fail=0
# $1 = expected exit, $2 = expected substring of the output, $3 = what the output path holds
# afterwards (new = this run's video, old = the earlier video, none), $4 = description, then the
# journal lines. FAIL_CMD may be set in the caller's environment; OLD=1 puts an earlier video at
# the output path first; RUN_PATH replaces PATH for the script.
t() {
  local rc_exp=$1 msg=$2 video=$3 name=$4; shift 4
  local j="$T/j.jsonl" out="$T/out.webm" got rc has
  printf '%s\n' "$@" > "$j"; rm -f "$out" "$T/out.part.webm"
  [ -n "${OLD:-}" ] && echo old > "$out"
  got=$(env PATH="${RUN_PATH:-$T/bin:$PATH}" STATE="$T/state" PACE=0 END_HOLD=0 "$BASH" "$S" "$j" "$out" "$T/auth.json" http://x/ 2>&1)
  rc=$?
  if [ -s "$out" ]; then has=$(cat "$out"); else has=none; fi
  if [ -e "$T/out.part.webm" ]; then has="$has+part"; fi
  if [ "$rc" = "$rc_exp" ] && [[ "$got" == *"$msg"* ]] && [ "$has" = "$video" ]; then
    pass=$((pass+1))
  else
    fail=$((fail+1)); echo "FAIL $name: rc=$rc (want $rc_exp), video=$has (want $video)"; echo "$got" | sed 's/^/    /'
  fi
}

GOTO='{"action":"goto","url":"http://x/"}'
CLICK='{"action":"click","css":"#a"}'

# === complete replay
t 0 "OK: $T/out.webm" new "valid journal" "$GOTO" '{"action":"screenshot","note":"c1"}' \
  '{"action":"fill","css":"#q","value":""}' '{"action":"press","key":"Enter"}' "$CLICK"
OLD=1 t 0 "every step replayed" new "repeat run replaces the earlier video" "$GOTO"

# === invalid journal: stops before the browser, names the line
t 1 "journal line 3: invalid JSON" none "malformed JSON after a valid line" "$GOTO" "" '{"action":"click", broken'
t 1 "journal line 1: not a JSON object" none "array line" '[1,2]'
t 1 "journal line 1: goto needs url" none "goto without url" '{"action":"goto"}'
t 1 "journal line 2: fill needs value" none "fill without value" "$GOTO" '{"action":"fill","css":"#q"}'
t 1 "journal line 1: select needs value" none "select without value" '{"action":"select","css":"#s"}'
t 1 "press needs value or key" none "press without key" '{"action":"press"}'
t 1 "journal line 2: locator must be a string" none "numeric locator" "$GOTO" '{"action":"click","locator":5}'
t 1 "journal line 1: css must be a string" none "css as an object" '{"action":"click","css":{"a":1}}'
t 1 "the journal is not UTF-8 text" none "non-UTF-8 journal" "$(printf '{"action":"goto","url":"http://x/\xff"}')"

# === partial replay: exit 3, partial recording deleted, an earlier video kept
t 3 "INCOMPLETE: 1 failed or skipped" none "unknown action is skipped" "$GOTO" '{"action":"dance","css":"#a"}'
OLD=1 t 3 "out.webm not changed" old "repeat run that fails keeps the earlier video" "$GOTO" "$CLICK" '{"action":"dance"}'

# === browser failures
FAIL_CMD=run-code t 1 "no journal step was replayed" none "every step fails" "$GOTO" "$CLICK"
FAIL_CMD=video-stop t 1 "video-stop failed; partial video deleted" none "video-stop fails" "$GOTO"
FAIL_CMD=video-stop OLD=1 t 1 "video-stop failed" old "video-stop fails on a repeat run" "$GOTO"
FAIL_CMD=video-chapter t 0 "OK: $T/out.webm" new "screenshots are not chapter cards: video-chapter is never called" \
  "$GOTO" '{"action":"screenshot","note":"c1"}'
FAIL_CMD=close t 0 "OK with warnings: $T/out.webm" new "browser close fails after video-stop" "$GOTO"
FAIL_CMD=close t 0 "every step replayed; browser did not close after video-stop" new "failed close is named" "$GOTO"
FB='{"action":"click","locator":"getByRole(\"button\")","css":"#b"}'
FAIL_CODE=getByRole t 0 "OK with warnings: $T/out.webm" new "locator fails, css fallback works" "$GOTO" "$FB"
FAIL_CODE=getByRole t 0 "every step replayed; 1 step(s) replayed through the css fallback" new \
  "css fallback is counted" "$GOTO" "$FB"
FAIL_CODE=page.locator t 0 "OK: $T/out.webm" new "locator works, fallback unused" "$GOTO" "$FB"
FAIL_CODE=.click t 3 "INCOMPLETE: 1 failed" none "locator and css fallback both fail" "$GOTO" "$FB"
FAIL_CMD=resize t 1 "resize to 1280x800 failed" none "resize fails" "$GOTO"
NO_VIDEO=1 t 1 "video-stop wrote no video" none "video-stop writes nothing" "$GOTO"
NO_VIDEO=1 OLD=1 t 1 "video-stop wrote no video" old "video-stop writes nothing on a repeat run" "$GOTO"
FAIL_MV=1 t 1 "cannot move the video" none "the final move fails" "$GOTO"
FAIL_MV=1 OLD=1 t 1 "cannot move the video" old "the final move fails on a repeat run" "$GOTO"

# === missing python3: named as such, not as an invalid journal
mkdir -p "$T/nopy"
for c in basename cksum awk mktemp cat rm mkdir dirname du cut mv sleep; do
  ln -sf "$(command -v "$c")" "$T/nopy/$c"
done
ln -sf "$T/bin/playwright-cli" "$T/nopy/playwright-cli"
RUN_PATH="$T/nopy" t 1 "python3 not installed" none "python3 missing" "$GOTO"

# === cleanup steps: never recorded, never counted as replayed; a failure after recording is a warning
DEL='{"action":"click","css":"#del","cleanup":true}'
t 0 "OK: $T/out.webm" new "cleanup steps run outside the recording" "$GOTO" "$CLICK" "$DEL"
FAIL_CODE='#del' t 0 "cleanup incomplete" new "cleanup failure leaves a warning, not a failed video" "$GOTO" "$CLICK" "$DEL"
t 1 "no journal step was replayed" none "a journal of only cleanup steps records nothing" "$DEL"
t 1 "journal line 1: goto needs url" none "cleanup goto still needs url" '{"action":"goto","cleanup":true}'

# === asides are not replayed
FAIL_CODE='#aside' t 0 "OK: $T/out.webm" new "aside actions are skipped (a failing one would fail the video)" \
  "$GOTO" "$CLICK" '{"action":"click","css":"#aside","aside":true}'

# === viewport / device
VIEWPORT=440x956 DEVICE="iPhone 16 Pro Max" t 0 "OK: $T/out.webm" new "phone viewport and device" "$GOTO" "$CLICK"
VIEWPORT=big t 2 "VIEWPORT must be WxH" none "bad viewport" "$GOTO"

# === caption and typing reach the compiled code (the stub records nothing, so check the compile)
CAPJ="$T/cap.jsonl"
printf '%s\n' '{"action":"click","step":1,"caption":"Тестовий підпис 7","css":"#e"}' \
  '{"action":"fill","step":1,"css":"#n","value":"Кава"}' '{"action":"click","step":2,"css":"#s"}' > "$CAPJ"
mkdir -p "$T/capbin"; cat > "$T/capbin/playwright-cli" <<'EOS'
#!/usr/bin/env bash
shift; [ "$1" = run-code ] && printf '%s\n@@@\n' "$2" >> "$CAPLOG"
[ "$1" = video-start ] && printf '%s' "$2" > "$STATE"; [ "$1" = video-stop ] && echo new > "$(cat "$STATE")"; exit 0
EOS
chmod +x "$T/capbin/playwright-cli"; rm -f "$T/caplog"
env PATH="$T/capbin:$PATH" CAPLOG="$T/caplog" STATE="$T/state" PACE=0 END_HOLD=0 "$BASH" "$S" "$CAPJ" "$T/cap.webm" "$T/auth.json" http://x/ >/dev/null 2>&1
nth() { awk -v n="$1" 'BEGIN{RS="@@@\n"} NR==n' "$T/caplog"; }
c1=$(nth 1); c2=$(nth 2); c3=$(nth 3)
chk() { if eval "$1"; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $2"; fi; }
chk '[[ "$c1" == *"Тестовий підпис 7"* && "$c1" == *"op: '"'"'cursor'"'"'"* ]]' "caption and cursor on the step's first action"
chk '[[ "$c2" == *"Тестовий підпис 7"* && "$c2" == *"pressSequentially(\"Кава\""* ]]' "the caption holds within the step; fill is typed"
chk '[[ "$c3" == *"text: null"* ]]' "a new step without a caption clears the banner"
rm -f "$T/caplog"
env PATH="$T/capbin:$PATH" CAPLOG="$T/caplog" STATE="$T/state" PACE=0 END_HOLD=0 OVERLAY=0 "$BASH" "$S" "$CAPJ" "$T/cap.webm" "$T/auth.json" http://x/ >/dev/null 2>&1
chk '! grep -q "docgen-caption\|pressSequentially" "$T/caplog"' "OVERLAY=0 records without banner, cursor or typing"

echo "replay-screencast: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
