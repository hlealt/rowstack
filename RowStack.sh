#!/bin/bash
# Row Stack - the consoles-carousel redesign (rows: Genres/Collections/Consoles/System, one games
# page, System-row settings). Launches app.py the way PortMaster launches its own menu (python3 +
# its bundled PySDL2). Log: /roms/tools/RowStack/app.log
APP="/roms/tools/RowStack"
# Data (index, tags, collections, staged edits) lives in ITS OWN subfolder so a deploy's stale-*.py
# sweep (SPEC.md § Deploying) can never catch it. The PC `game-library` CLI reads this folder's
# marks.json and deletions.jsonl by exact path, so a tag made here still reaches the PC.
DATA="$APP/data"
# Writes the edits Row Stack staged (favorites, play counts, settings, collections - SPEC.md § Decisions),
# ONLY while EmulationStation is not running: a rescue EmulationStation (BaRT option 1) would
# rewrite the game lists from memory when it stops, so this refuses while it is running and the
# edits stay staged for the next normal start (Row Stack itself never stops or restarts
# EmulationStation - owner ruling 2026-09-28). Row Stack has no Exit since the standalone
# boot change (owner ruling 2026-09-15), and the power button, a crash or a flat battery skip every exit
# path. THE common path is now app.py itself: it runs `RowStack.sh --save` the moment a game ends, behind
# its loading picture (owner ruling 2026-09-15 night - the save cost 1.72 s of the 5.85 s launch AFTER a
# game, and it is paid where the owner is already waiting). ⚠ The call before every start below STAYS,
# and is the SAFETY NET: a crash, a flat battery or a kill mid-game never reaches app.py's call. The
# three power rows call this too (`RowStack.sh --save`). One function, three triggers. NOTE that
# for Restart Row Stack (`systemctl restart emulationstation`) that prefix is the ONLY save that
# happens: the restart SIGTERMs this whole unit's cgroup, so nothing after the app.py line below
# runs.
# As ark, so the files stay ark's. Capped at 60 s: a hung save must never keep Row Stack from starting;
# the edits stay staged for the next try. `pidof`, never `pgrep -x`: the name is 16 characters and the
# kernel's process name holds 15, so `pgrep -x emulationstation` never matches anything.
# Exit 3, never 0, when EmulationStation is running: nothing was saved, and app.py's caller needs
# to tell that apart from a save that worked - it says so on screen and leaves the header's
# attention mark up instead of clearing it for a save that never happened. Nothing branches on the
# other two callers' exit code (the start-up net's output goes to the log; the power rows run
# `--save; systemctl poweroff`), so this code reaches only the caller that wants it.
# `sudo -n`, like the launch path: NOPASSWD is set on this device and app.py runs as root, so a
# prompt is unreachable - but if one ever appeared it would hang the front-end behind a still
# picture with no key that dismisses it and no Exit to leave by.
save_staged() {
  [ -f "$DATA/collections-pending.json" ] || return 0
  pidof emulationstation >/dev/null && return 3
  sudo -n -u ark timeout 60 python3 "$APP/es_collections.py" --apply --root /roms --data "$DATA"
  local rc=$?; sync; return $rc
}
if [ "$1" = "--save" ]; then
  save_staged
  exit
fi
CUR_TTY=/dev/tty1
export TERM=linux
sudo chmod 666 $CUR_TTY
# Clear, and write nothing: at boot the Plymouth unicorn stays up until app.py closes it, and any text
# left on this screen would flash between the unicorn and Row Stack's own loading picture.
printf "\033c" > $CUR_TTY
# Export the launch config the PC cannot read (ext4). NEVER export es_settings.cfg: it holds the ScreenScraper login.
mkdir -p /roms/_es-export
# cmp first: the file rarely changes, and an unconditional cp was an SD write on every launch.
cmp -s "/etc/emulationstation/es_systems.cfg" "/roms/_es-export/es_systems.cfg" \
  || cp -f "/etc/emulationstation/es_systems.cfg" "/roms/_es-export/" 2>/dev/null
export SDL_GAMECONTROLLERCONFIG_FILE="/roms/tools/PortMaster/gamecontrollerdb.txt"
export PYSDL2_DLL_PATH="/usr/lib"
# Keep the PREVIOUS run's log. `>` alone truncated it on every launch, so the evidence for
# anything the owner hit was destroyed by his next launch - which is exactly what happened on
# 2026-09-14 when Remote services would not turn back on and app.log held only "exit=0".
[ -f "$APP/app.log" ] && mv -f "$APP/app.log" "$APP/app.log.1"
# The safety net, not the common path: after a normal session app.py already saved at the end of the
# game, nothing is staged, and this returns on its first line without spawning anything.
save_staged > "$APP/app.log" 2>&1
sudo --preserve-env=SDL_GAMECONTROLLERCONFIG_FILE,PYSDL2_DLL_PATH python3 "$APP/app.py" --root /roms --data "$DATA" >> "$APP/app.log" 2>&1
echo "exit=$?" >> "$APP/app.log"
sudo systemctl restart oga_events &
printf "\033c" > $CUR_TTY
sync
