#!/usr/bin/env bash
#
# Sign the generated Xcode archive with an App Store distribution cert +
# provisioning profile created via the App Store Connect API key, then upload to
# TestFlight.  RUN ON THE MAC, after build_ios.sh + configure_xcode.sh.
#
# This captures the exact (fiddly) headless-signing recipe that worked on the
# AWS EC2 Mac.  For a NEW build, first bump CFBundleVersion (Build number) --
# App Store Connect rejects a duplicate build number.
#
# Required env (identifiers, not secrets; the .p8 stays on the Mac):
#   BFF_ASC_KEY_ID     e.g. KJ3CY7HWBX  (also the AuthKey_<ID>.p8 filename)
#   BFF_ASC_ISSUER_ID  the App Store Connect issuer UUID
#   BFF_ASC_TEAM_ID    e.g. G2LH9HFSJ4
#   BFF_P8_PATH        default ~/.appstoreconnect/private_keys/AuthKey_<KEYID>.p8
#
# Prereqs on PATH/venv: a Python with pyjwt+cryptography+requests (we use
# ~/pgvenv), openssl, and Xcode.  mk_signing.py must sit next to this script.

set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
: "${BFF_ASC_KEY_ID:?set BFF_ASC_KEY_ID}"; : "${BFF_ASC_ISSUER_ID:?set BFF_ASC_ISSUER_ID}"; : "${BFF_ASC_TEAM_ID:?set BFF_ASC_TEAM_ID}"
BFF_P8_PATH="${BFF_P8_PATH:-$HOME/.appstoreconnect/private_keys/AuthKey_${BFF_ASC_KEY_ID}.p8}"
PY="${BFF_PY:-$HOME/pgvenv/bin/python3}"
STAGE="$HERE/stage/pygame-ios-template"
KC=build.keychain; KCPASS="bff-build-2026"
BID=com.kadie.bunnyfeedingfrenzy
SIGN="$HOME/build/signing"; mkdir -p "$SIGN" "$HOME/build"

# 1) Fresh build keychain (headless: no login keychain exists) -------------
security delete-keychain "$KC" 2>/dev/null || true
security create-keychain -p "$KCPASS" "$KC"
security set-keychain-settings -lut 36000 "$KC"
security unlock-keychain -p "$KCPASS" "$KC"

# 2) Distribution cert + App Store profile via the ASC API -----------------
cd "$SIGN"
openssl req -new -newkey rsa:2048 -nodes -keyout dist.key -out dist.csr -subj "/CN=BFF Distribution/C=US" 2>/dev/null
BFF_ASC_KEY_ID="$BFF_ASC_KEY_ID" BFF_ASC_ISSUER_ID="$BFF_ASC_ISSUER_ID" "$PY" "$HERE/mk_signing.py"
source "$SIGN/signing_env.sh"   # -> BFF_PROFILE_NAME, BFF_CERT_ID

# 3) Import identity + full cert chain, open the key ACL for codesign -------
openssl x509 -inform DER -in dist.cer -out dist.pem 2>/dev/null
openssl pkcs12 -export -inkey dist.key -in dist.pem -out dist.p12 -passout pass:bff -name "BFF Dist" 2>/dev/null
curl -sO https://www.apple.com/certificateauthority/AppleWWDRCAG3.cer
curl -s https://www.apple.com/appleca/AppleIncRootCertificate.cer -o root.cer
security import dist.p12 -P bff -A -t cert -f pkcs12 -k "$KC" >/dev/null 2>&1
security import AppleWWDRCAG3.cer -k "$KC" >/dev/null 2>&1 || true
security import root.cer -k "$KC" >/dev/null 2>&1 || true
security list-keychains -d user -s "$KC" System.keychain /System/Library/Keychains/SystemRootCertificates.keychain
security default-keychain -s "$KC"
security set-key-partition-list -S apple-tool:,apple: -s -k "$KCPASS" "$KC" >/dev/null 2>&1
# Trust the Apple root so codesign can build the cert chain on this headless Mac.
# The trust-settings call itself "fails" (no GUI: 'authorization was denied'),
# but importing the root into the System keychain is what unblocks codesign
# (otherwise: 'unable to build chain to self-signed root' + errSecInternalComponent).
openssl x509 -inform DER -in root.cer -out root.pem 2>/dev/null || true
openssl x509 -inform DER -in AppleWWDRCAG3.cer -out wwdr.pem 2>/dev/null || true
sudo security add-trusted-cert -d -r trustRoot   -k /Library/Keychains/System.keychain root.pem 2>/dev/null || true
sudo security add-trusted-cert -d -r trustAsRoot -k /Library/Keychains/System.keychain wwdr.pem 2>/dev/null || true
mkdir -p "$HOME/Library/MobileDevice/Provisioning Profiles"
cp profile.mobileprovision "$HOME/Library/MobileDevice/Provisioning Profiles/"
security find-identity -v -p codesigning "$KC" | grep Distribution

# 4) Archive with manual distribution signing ------------------------------
cd "$STAGE"
rm -rf "$HOME/build/BunnyFeedingFrenzy.xcarchive"
xcodebuild -project pygame-ios.xcodeproj -scheme pygame-ios -configuration Release \
  -destination "generic/platform=iOS" -archivePath "$HOME/build/BunnyFeedingFrenzy.xcarchive" \
  CODE_SIGN_STYLE=Manual DEVELOPMENT_TEAM="$BFF_ASC_TEAM_ID" \
  CODE_SIGN_IDENTITY="iPhone Distribution: Michael Kadie ($BFF_ASC_TEAM_ID)" \
  PROVISIONING_PROFILE_SPECIFIER="$BFF_PROFILE_NAME" \
  archive

# 5) Export + upload to TestFlight -----------------------------------------
cat > "$HOME/build/ExportOptions.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>method</key><string>app-store-connect</string>
  <key>destination</key><string>upload</string>
  <key>teamID</key><string>$BFF_ASC_TEAM_ID</string>
  <key>signingStyle</key><string>manual</string>
  <key>signingCertificate</key><string>iPhone Distribution: Michael Kadie ($BFF_ASC_TEAM_ID)</string>
  <key>provisioningProfiles</key><dict><key>$BID</key><string>$BFF_PROFILE_NAME</string></dict>
  <key>uploadSymbols</key><true/>
</dict></plist>
PLIST
rm -rf "$HOME/build/export"
xcodebuild -exportArchive -archivePath "$HOME/build/BunnyFeedingFrenzy.xcarchive" \
  -exportPath "$HOME/build/export" -exportOptionsPlist "$HOME/build/ExportOptions.plist" \
  -authenticationKeyPath "$BFF_P8_PATH" \
  -authenticationKeyID "$BFF_ASC_KEY_ID" -authenticationKeyIssuerID "$BFF_ASC_ISSUER_ID" \
  -allowProvisioningUpdates
echo "Uploaded to TestFlight. Watch processing in App Store Connect."
