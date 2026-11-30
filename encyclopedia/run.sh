#!/bin/bash
# The Encyclopedia launcher.
# ⚠⚠ ON THE CARD THIS FILE IS /roms/tools/Encyclopedia.sh - the tools ROOT, ONE LEVEL ABOVE the
# program folder /roms/tools/Encyclopedia/. `make_deploy.py` renames and places it; never copy it by
# hand into the program folder, where it runs nothing (Row Stack lost hours to exactly that on
# 2026-09-15: memory/20260915-i-the-launcher-that-runs-is-not-the-one-in-the-program-folder.md).
#
#   /roms/tools/Encyclopedia.sh                 opens Find (the ways in)
#   /roms/tools/Encyclopedia.sh --page megadrive  opens that machine's page
#
# Launched from Row Stack (launch_script: Row Stack releases the display, runs this, takes it back)
# or from EmulationStation's Tools menu. B on the last page leaves the program and this script ends.
# If the program CRASHES, the script ends on a controller-dismissable box (reference/device.md): a
# script that just exits there leaves the owner on a dead screen. Log: /roms/tools/Encyclopedia/app.log
[ "$(id -u)" -ne 0 ] && exec sudo -- "$0" "$@"
APP="/roms/tools/Encyclopedia"
CURR_TTY="/dev/tty1"
export TERM=linux
chmod 666 "$CURR_TTY" /dev/uinput 2>/dev/null
printf "\033c" > "$CURR_TTY"
export SDL_GAMECONTROLLERCONFIG_FILE="/roms/tools/PortMaster/gamecontrollerdb.txt"
export PYSDL2_DLL_PATH="/usr/lib"
# keep the previous run's log: the evidence for a crash must survive the next launch
[ -f "$APP/app.log" ] && mv -f "$APP/app.log" "$APP/app.log.1"
python3 "$APP/app.py" --data "$APP/data" "$@" > "$APP/app.log" 2>&1
code=$?
echo "exit=$code" >> "$APP/app.log"
if [ "$code" -ne 0 ]; then
  export SDL_GAMECONTROLLERCONFIG_FILE="/opt/inttools/gamecontrollerdb.txt"
  pgrep -f gptokeyb | xargs kill -9 2>/dev/null
  /opt/inttools/gptokeyb -1 "Encyclopedia.sh" -c "/opt/inttools/keys.gptk" >/dev/null 2>&1 &
  ExitMenu() { printf "\033c" > "$CURR_TTY"; printf "\e[?25h" > "$CURR_TTY"
               pkill -f "gptokeyb -1 Encyclopedia.sh" || true; exit 0; }
  trap ExitMenu EXIT
  dialog --backtitle "Encyclopedia" --msgbox "The Encyclopedia stopped with an error (code $code).\n\nWhat happened is in tools/Encyclopedia/app.log.\n\nPress A to go back." 12 46 > "$CURR_TTY"
fi
printf "\033c" > "$CURR_TTY"
