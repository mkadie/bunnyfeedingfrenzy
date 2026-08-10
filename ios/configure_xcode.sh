#!/usr/bin/env bash
#
# Apply Bunny Feeding Frenzy's iOS project settings to a freshly generated
# pygame-ios Xcode project.  Run AFTER build_ios.sh, on the Mac, from ios/:
#
#   ./build_ios.sh && ./configure_xcode.sh
#
# build_ios.sh re-downloads a pristine template each run, so these settings must
# be re-applied after every regeneration.  Idempotent.  (The app CODE fixes --
# sys.path insert, font fallback -- live in the repo, so no code patching here.)

set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
STAGE="${1:-$HERE/stage}/pygame-ios-template"
PROJ="$STAGE/pygame-ios.xcodeproj/project.pbxproj"
PL="$STAGE/pygame-ios/pygame-ios-Info.plist"
ICON_SRC="$HERE/AppIcon-1024.png"
PB=/usr/libexec/PlistBuddy

[ -f "$PROJ" ] || { echo "No project at $PROJ -- run build_ios.sh first."; exit 1; }

# --- App icon: overwrite the template placeholder (Contents.json already points
#     at this filename, single 1024 universal icon, no alpha). ---
cp "$ICON_SRC" "$STAGE/pygame-ios/Images.xcassets/AppIcon.appiconset/pygame_ce_powered.png"

# --- pbxproj: bundle id + deployment target.  (TARGETED_DEVICE_FAMILY=1,2 and
#     ENABLE_BITCODE=NO are already correct in the template.) ---
sed -i.bak  "s/com\.example\.pygame-ios/com.kadie.bunnyfeedingfrenzy/g" "$PROJ"
sed -i.bak2 "s/IPHONEOS_DEPLOYMENT_TARGET = 13.0/IPHONEOS_DEPLOYMENT_TARGET = 15.0/g" "$PROJ"
rm -f "$PROJ.bak" "$PROJ.bak2"

# --- Info.plist: display name, version, landscape-only.
#     (ITSAppUsesNonExemptEncryption=false is already set; no cam/mic/motion keys.) ---
$PB -c "Set :CFBundleDisplayName Bunny Feeding Frenzy" "$PL"
$PB -c "Set :CFBundleName Bunny Feeding Frenzy"        "$PL" 2>/dev/null || true
$PB -c "Set :CFBundleShortVersionString 1.0"          "$PL"
$PB -c "Set :CFBundleVersion ${BFF_BUILD_NUMBER:-1}"  "$PL"
# SDL2 references CoreBluetooth (game controllers); we're touch-only but Apple
# still requires a purpose string (ITMS-90683) or Beta App Review flags it.
$PB -c "Add :NSBluetoothAlwaysUsageDescription string Bunny Feeding Frenzy does not use Bluetooth." "$PL" 2>/dev/null \
  || $PB -c "Set :NSBluetoothAlwaysUsageDescription Bunny Feeding Frenzy does not use Bluetooth." "$PL"
for K in UISupportedInterfaceOrientations "UISupportedInterfaceOrientations~ipad"; do
  $PB -c "Delete :$K" "$PL" 2>/dev/null || true
  $PB -c "Add :$K array" "$PL"
  $PB -c "Add :$K: string UIInterfaceOrientationLandscapeLeft"  "$PL"
  $PB -c "Add :$K: string UIInterfaceOrientationLandscapeRight" "$PL"
done

# --- Strip build intermediates the pygame-ios template wrongly bundles into
#     app_packages: .a static libs + meson ".p" dirs full of .o object files.
#     The App Store rejects standalone libraries ("Invalid bundle structure").
#     The runtime only needs the .so extension modules + .py, which stay. ---
for AP in app_packages.iphoneos app_packages.iphonesimulator; do
  APD="$STAGE/pygame-ios/$AP"
  [ -d "$APD" ] || continue
  find "$APD" -name "*.a" -delete 2>/dev/null || true
  find "$APD" -type d -name "*.p" -exec rm -rf {} + 2>/dev/null || true
  find "$APD" -name "*.o" -delete 2>/dev/null || true
done

echo "Configured: com.kadie.bunnyfeedingfrenzy | iOS 15 | Universal | v1.0 | landscape-only | icon | app_packages de-junked"
