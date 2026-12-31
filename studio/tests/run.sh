#!/bin/bash
# run.sh : all studio tests, in 5 groups side by side (they work on throwaway copies)
cd "$(dirname "$0")/../.."; [ -f studio.json ] || { X=$(mktemp -d); echo '{"name":"Example Channel","handle":"@examplechannel","language":"English"}' > "$X/channel.json"; echo "{\"name\":\"Nightspool\",\"supabase\":\"aaaaaaaaaaaaaaaaaaaa\",\"channels\":{\"examplechannel\":\"$X\"}}" > "$X/studio.json"; export NIGHTSPOOL_STUDIO="$X/studio.json"; }      # a studio without a channel yet: the tests get an invented one
N=$(python3 - <<'P'
import sys; sys.path.insert(0,'studio/tests'); import unittest
def flat(s):
    for t in s: yield from flat(t) if isinstance(t, unittest.TestSuite) else [t]
T=[t.id() for m in ('test_studio','test_footage','test_fit','test_youtube','test_instagram','test_songs','test_replies','test_pulse','test_capacity','test_elevenlabs','test_config','test_learn','test_engines','test_style','test_draw','test_adopt') for t in flat(unittest.defaultTestLoader.loadTestsFromName(m))]; [print(' '.join(T[i::5])) for i in range(5)]
P
); F=$(mktemp -d); i=0; while read -r l; do i=$((i+1)); (cd studio/tests && python3 -m unittest $l > "$F/$i" 2>&1; echo $? > "$F/$i.code") & done <<< "$N"; wait; cat "$F"/? | grep -E "^Ran|^FAIL|^ERROR|Error:"; grep -qv '^0$' "$F"/*.code && { echo FAILED; cat "$F"/? | tail -40; exit 1; } || echo "all fine"
