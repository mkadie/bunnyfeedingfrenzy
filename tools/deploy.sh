#!/bin/bash
# Put Bunny Feeding Frenzy on a Badgeware Tufty 2350.
#
#   tools/deploy.sh                    stage, then copy to the badge in disk mode
#                                      (double-tap RESET; the drive mounts as TUFTY)
#   tools/deploy.sh --mount /media/u/TUFTY   same, naming the mount point
#   tools/deploy.sh --mpremote         stage, then copy over USB serial (mpremote)
#   tools/deploy.sh --stage-only DIR   only lay the app out in DIR
#
# The app lands in apps/bunny_feeding_frenzy on the badge drive, which the
# firmware sees as /system/apps/bunny_feeding_frenzy.  Run tools/bake_sprites.py
# first if pixelart.py or the screenshots changed.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
APP=bunny_feeding_frenzy
MODE=disk; MOUNT=""; STAGE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --mount) MOUNT="$2"; shift 2;;
    --mpremote) MODE=mpremote; shift;;
    --stage-only) MODE=stage; STAGE="$2"; shift 2;;
    *) echo "unknown option $1" >&2; exit 2;;
  esac
done
[ -n "$STAGE" ] || STAGE=$(mktemp -d)/$APP

# The cap driver lives in the SipNPuff repo (a sibling submodule in Badgeware_Tufty);
# the Qw/ST Pad driver and the stick tilt maths in Badgeware_Tufty/badge_apps/lib.
DRIVER=${SIPNPUFF_DRIVER:-$HERE/../SipNPuff/host/micropython/sipnpuff_badge.py}
BADGE_LIB=${BADGE_LIB:-$HERE/../badge_apps/lib}

rm -rf "$STAGE"; mkdir -p "$STAGE/assets" "$STAGE/screenshots"
for f in _compat.py config.py config_basic.py game.py entities.py highscores.py \
         sponsors.py Sponsors.txt input_schemes.py aim_schemes.py; do
  cp "$HERE/$f" "$STAGE/"
done
for f in __init__.py backend_badge.py aim_keys.py aim_imu.py fire_badge.py \
         pixelart.py sprite_index.py icon.png cap.json; do
  cp "$HERE/badge/$f" "$STAGE/"
done
cp "$HERE/badge/assets/sprites.png" "$STAGE/assets/"
cp "$HERE"/badge/screenshots/*.png "$STAGE/screenshots/"
if [ -f "$DRIVER" ]; then cp "$DRIVER" "$STAGE/"
else echo "warning: no SipNPuff driver at $DRIVER -- the cap link will be off" >&2; fi
for f in qwstpad_badge.py stick_tilt.py; do
  if [ -f "$BADGE_LIB/$f" ]; then cp "$BADGE_LIB/$f" "$STAGE/"
  else echo "warning: no $f in $BADGE_LIB -- the Qw/ST Pad / bay-mount tilt will be off" >&2; fi
done
echo "staged $(find "$STAGE" -type f | wc -l) files, $(du -sh "$STAGE" | cut -f1) in $STAGE"

case "$MODE" in
  stage) exit 0;;
  disk)
    if [ -z "$MOUNT" ]; then
      for m in /media/"$USER"/TUFTY /run/media/"$USER"/TUFTY /media/TUFTY; do
        [ -d "$m" ] && MOUNT=$m && break
      done
    fi
    [ -n "$MOUNT" ] && [ -d "$MOUNT/apps" ] || {
      echo "badge drive not found (double-tap RESET for disk mode, or pass --mount)" >&2; exit 1; }
    rm -rf "${MOUNT:?}/apps/$APP"
    cp -r "$STAGE" "$MOUNT/apps/$APP"
    sync
    echo "copied to $MOUNT/apps/$APP -- eject the drive and press RESET";;
  mpremote)
    MP=${MPREMOTE:-mpremote}
    "$MP" fs mkdir ":/system/apps/$APP" 2>/dev/null || true
    "$MP" fs cp -r "$STAGE/." ":/system/apps/$APP/"
    echo "copied over mpremote to /system/apps/$APP";;
esac
