#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ -z "${ANDROID_HOME:-}" ]; then
  if [ -d "/opt/homebrew/share/android-commandlinetools" ]; then
    ANDROID_HOME="/opt/homebrew/share/android-commandlinetools"
  elif [ -d "/usr/local/lib/android/sdk" ]; then
    ANDROID_HOME="/usr/local/lib/android/sdk"
  elif [ -d "$HOME/Library/Android/sdk" ]; then
    ANDROID_HOME="$HOME/Library/Android/sdk"
  else
    echo "ANDROID_HOME is not set and no Android SDK was found." >&2
    exit 1
  fi
fi

if [ -z "${JAVA_HOME:-}" ]; then
  if [ -d "/opt/homebrew/opt/openjdk@21" ]; then
    JAVA_HOME="/opt/homebrew/opt/openjdk@21"
  else
    JAVA_HOME="$(dirname "$(dirname "$(readlink -f "$(command -v javac)")")")"
  fi
fi

BT="${BUILD_TOOLS:-$ANDROID_HOME/build-tools/34.0.0}"
JAR="$ANDROID_HOME/platforms/android-34/android.jar"
KS="${SIGNING_KEYSTORE:-$PWD/signing.p12}"
VERSION_CODE="${VERSION_CODE:-1}"
if [ -z "${VERSION_NAME:-}" ]; then
  if [ -f "../version.txt" ]; then
    VERSION_NAME="$(tr -d '[:space:]' < ../version.txt)"
  else
    VERSION_NAME="0.1.0"
  fi
fi

rm -rf build && mkdir -p build/gen build/classes build/dex
"$BT/aapt2" compile --dir res -o build/res.zip
"$BT/aapt2" link -o build/base.apk -I "$JAR" --manifest AndroidManifest.xml build/res.zip \
  --java build/gen --min-sdk-version 23 --target-sdk-version 28 \
  --version-code "$VERSION_CODE" --version-name "$VERSION_NAME"

"$JAVA_HOME/bin/javac" --release 8 -classpath "$JAR" -d build/classes \
  src/com/photoframe/navbar/*.java build/gen/com/photoframe/navbar/R.java

if command -v d8 >/dev/null 2>&1; then
  JAVA_HOME="$JAVA_HOME" d8 --min-api 23 --lib "$JAR" --output build/dex \
    build/classes/com/photoframe/navbar/*.class
elif [ -x "$ANDROID_HOME/cmdline-tools/latest/bin/d8" ]; then
  JAVA_HOME="$JAVA_HOME" "$ANDROID_HOME/cmdline-tools/latest/bin/d8" --min-api 23 --lib "$JAR" --output build/dex \
    build/classes/com/photoframe/navbar/*.class
else
  "$BT/d8" --min-api 23 --lib "$JAR" --output build/dex \
    build/classes/com/photoframe/navbar/*.class
fi

"$JAVA_HOME/bin/jar" --update --no-manifest --file build/base.apk -C build/dex classes.dex
"$BT/zipalign" -f 4 build/base.apk build/aligned.apk

if [ ! -f "$KS" ]; then
  "$JAVA_HOME/bin/keytool" -genkeypair -keystore "$KS" -storepass android -keypass android \
    -alias navhome -keyalg RSA -keysize 2048 -validity 10000 -dname 'CN=Frame Nav' >/dev/null 2>&1
fi

"$BT/apksigner" sign --ks "$KS" --ks-pass pass:android --key-pass pass:android \
  --out build/frame-nav.apk build/aligned.apk
"$BT/apksigner" verify build/frame-nav.apk
echo "Built $PWD/build/frame-nav.apk"
