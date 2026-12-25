# Experimental Kodi RC2 / legacy Starfish test

Target: LG CineBeam PJTR HU70LS (webOS 4.x). Kodi's software decoder plays Tvheadend streams but is too slow. The hardware decoder crashes when playback starts. An earlier crash trace showed LG's OpenMAX/RPC libraries during Starfish initialization; the current RC2 crash trace is not available.

## Hypothesis

Kodi RC2's native media pipeline sends optional adaptive-resolution, event and seek parameters not present in the older video-only load contract. Older firmware may reject them or crash while initializing. The patch uses a leaner load payload only when the device reports webOS < 5 (including an unknown platform code of 0), **and** has no Wayland exported-window support, for clear non-Dolby-Vision playback. It keeps native video/audio decode, ACB and stream dimensions. It does not claim to fix Dolby Vision, modify LG firmware, or fall back to software decoding. The earlier Omega crash means this hypothesis may not explain the underlying issue.

## Build and test

The dedicated Actions workflow builds the full upstream RC2 source with the compatibility patch and bundles the matching pvr.hts client. Download the IPK from the workflow artifact. The app ID remains `org.xbmc.kodi`, so installing it may replace an existing Kodi installation. Back up Kodi's profile/settings first and retain the original IPK for rollback. Do not uninstall the existing Kodi before backing it up.

1. Install the IPK on the target device.
2. Enable the Starfish decoder and configure Tvheadend if needed.
3. Start a known clear H.264 HD channel; check picture, sound, smoothness and switching.
4. If that works, try a recording and local video. Seeking is deliberately experimental (legacy `late_Iframe` mode).
5. If it crashes, retain the log from the failed session. The marker `PJTR compatibility v1` logs the actual load payload at INFO for clear non-DV legacy playback (no Kodi debug setting required). If logs roll over, also check kodi.old.log.

The workflow verifies the package contains the native PVR addon and standard Kodi application ID; CI success is not a hardware test. No physical device testing has been done.
