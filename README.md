# Frame Nav

Companion Android app and Home Assistant (HACS) integration for rooted Android photo frames (tested on the Kodak RCF-1018F, Android 6.0.1 / RK3126).

## Features

### Android App (`android/`, `com.photoframe.navbar`)
- **Floating Accessibility Navigation Bar:** Draggable, collapsible **Back / Home / Apps** overlay for firmware whose `SystemUI` omits the stock navigation bar.
- **Boot Launcher:** Waits for network connectivity at boot and launches Home HQ (`com.wesbos.homehq`) or falls back to Firefox (`org.mozilla.firefox`) on your configured URL.
- **Local HTTP API (port `8085`):**
  - `GET/POST /status` — current `awake` state, hardware `brightness` (`0..255`), and `schedule` state
  - `GET/POST /sleep` — puts screen to sleep (`KEYCODE_SLEEP`; physical Power button or `/wake` wakes immediately)
  - `GET/POST /wake` — wakes screen with `ACQUIRE_CAUSES_WAKEUP` + `KEYCODE_WAKEUP`
  - `GET/POST /brightness?value=0..255` — updates system & `rk28_bl` backlight brightness
  - `GET/POST /schedule?sleep=HH:MM&wake=HH:MM&enabled=true|false` — programs daily `AlarmManager.RTC_WAKEUP` alarms (persisted across reboots)
  - `GET/POST /open?app=homehq|immich` — opens Home HQ or ImmichFrame

### Home Assistant Integration (`custom_components/frame_nav/`)
Installable via **HACS** as a custom repository:
- **Display `light` entity:** Turn screen on/off (`/wake` / `/sleep`) and adjust brightness (`0..255`).
- **Daily sleep schedule `switch`:** Toggle the frame's built-in RTC sleep/wake schedule.
- **Sleep time & Wake time `time` entities:** Configure daily sleep/wake times from the HA UI.
- **Launcher `button` entities:** Switch between **Home HQ** and **ImmichFrame**.
- **Diagnostic `sensor` entities:** Next scheduled sleep and wake timestamps.

---

## Android Setup

### Build from source
Requires JDK 17+ and Android SDK `build-tools;34.0.0` + `platforms;android-34`:

```sh
bash android/test.sh
bash android/build.sh
```

The APK is output to `android/build/frame-nav.apk`.

### Install & enable on the frame
```sh
adb install -r android/build/frame-nav.apk
adb shell settings put secure enabled_accessibility_services com.photoframe.navbar/com.photoframe.navbar.NavAccessibilityService
adb shell settings put secure accessibility_enabled 1
adb shell am start -n com.photoframe.navbar/.MainActivity --es ha_url https://your-home-assistant/ --ez boot_open_ha true
```

> **Note:** Sleep/wake and brightness control execute `input keyevent` and backlight sysfs writes via `su`, so the frame must have working `su` access. Assign a static DHCP lease to the frame on your router so its LAN IP remains fixed.

---

## Home Assistant (HACS) Installation

1. In Home Assistant, open **HACS → ⋮ → Custom repositories**.
2. Add this repository URL with category **Integration**.
3. Search for **Frame Nav** and install it, then restart Home Assistant.
4. Go to **Settings → Devices & Services → Add Integration → Frame Nav**, and enter your frame's IP address and port (`8085`).

*(Before submitting or releasing under your own GitHub account, update `documentation`, `issue_tracker`, and `codeowners` in `custom_components/frame_nav/manifest.json`.)*

---

## Testing

```sh
# Android host-side unit tests + APK build
bash android/test.sh
bash android/build.sh

# Home Assistant integration & API tests
pytest -v
```

## CI / CD

- **`.github/workflows/ci.yml`**: Runs Java unit tests, builds & verifies `frame-nav.apk` (uploaded as an artifact), runs `pytest` against Home Assistant, and validates the integration with `hassfest` and `hacs/action`.
- **`.github/workflows/release.yml`**: Uses `release-please` on `main` to calculate SemVer bumps from Conventional Commits (updating `version.txt`, `CHANGELOG.md`, and `custom_components/frame_nav/manifest.json`) and open Release PRs. Merging a Release PR (or pushing a `v*` tag manually) creates a GitHub Release with `frame-nav.apk` and `frame-nav.apk.sha256` attached.
