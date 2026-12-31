#!/bin/bash
# Prints yes when the site has to be built, no otherwise. Called by .github/workflows/daily.yml.
#   bash tools/due.sh workflow_dispatch     a run started by hand always builds
#   bash tools/due.sh schedule              one build per weekday, on a finished session
now=${NOW:-$(date -u +%Y-%m-%dT%H)}      # NOW is only set by the tests
day=${now%T*}
hour=$((10#${now#*T}))
if [ "$1" = workflow_dispatch ]; then echo yes; exit; fi
if [ "$(date -u -d "$day" +%u)" -gt 5 ]; then echo no; exit; fi                         # Saturday or Sunday
if [ "$hour" -ge 22 ]; then echo no; exit; fi                                           # exchanges change session one after the other
if git log -30 --format=%s | grep -qxF "data: daily update $day"; then echo no; exit; fi    # already built today
echo yes
