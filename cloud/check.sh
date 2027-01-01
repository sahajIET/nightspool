#!/bin/bash
# check.sh : tries to break the storeroom's rules and asks the clock what is due, on the real database, inside tests that are always taken back. A check that got in the way of another one is tried once more
cd "$(dirname "$0")"; export REF=${STUDIO_REF:-$(python3 ../studio/config.py get ref)}
one() { for i in 1 2; do supabase db query --remote=$REF --file supabase/checks/$1.sql --output-format json --yes 2>/dev/null | python3 -c "
import sys,json
d=json.loads(sys.stdin.read() or '{}')
if 'rows' not in d: sys.exit(3 if '$i'=='1' else print('$1: did not run:', json.dumps(d)[:300]))
o=d['rows'][0]['outcome']; print('$1:', o['passed'],'of',o['of'], o['failed'] or '')" && return; sleep 3; done; }
for L in "storeroom clock backup calendar plan posting topics night" "songs texts comments live schedule partners superadmin$(supabase migration list --remote=$REF 2>/dev/null | grep -q '20261230080000.*20261230080000' && echo ' channels') brain"; do for t in $L; do one $t & done; wait; done
