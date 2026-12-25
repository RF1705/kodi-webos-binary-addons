# Experimental Kodi RC2 / legacy Starfish v2

Target: LG CineBeam PJTR HU70LS. Software decoding plays Tvheadend but too slowly. Hardware decoding crashes at playback start. v1's reduced payload still crashed. The device reported platform code 0, and the new kernel log showed Realtek decoder frees of unknown physical addresses. Neither establishes the actual failing function.

## v2 experiment

Inspired by the Cobalt shared A/V implementation: keep hardware A/V decode and Kodi's existing app ID, omit fixed frame-rate and LIVE fields, use the Cobalt provider/buffer/preroll fields and explicit audio presence, register the ACB media ID before Load if available, and avoid dereferencing private LG player/pipeline objects both on LOADCOMPLETED and on the first packet after flush. The original code path remains for newer, exported-window, protected and Dolby Vision playback. The experimental path is selected only when webOS < 5 (including missing platform code) and no exported window is available, for clear non-DV playback. No firmware modification or software fallback.

The public Feed/BufferFull retry and timestamp lead limits are already present in Kodi and are retained. The legacy path estimates buffered data using Kodi's local queues and last-fed PTS rather than reading internal GStreamer elements; seek precision and the existing LOADCOMPLETED-before-feeding assumption are not yet validated. The earlier Omega crash may still be inside vendor initialization, before any callback. Cobalt has been confirmed on a newer HU710PB, not this HU70LS.

## Test

Download the v2 IPK from the branch's Actions artifact. The app ID remains `org.xbmc.kodi`; back up existing settings and retain the original IPK for rollback. Install the IPK, enable Starfish, configure Tvheadend if necessary and play a clear H.264 HD channel. Check sound, smoothness and channel switching before recordings/seeking.

If it crashes, look for `PJTR compatibility v2` and `PJTR v2:` in kodi.log or kodi.old.log. The INFO checkpoints include pre-Load ACB registration, Load entry/return, raw and translated callback numbers (first 40 events), LOADCOMPLETED, Play and setTimeToDecode. No elevated privileges are required for Kodi's own log. Build verification is not a hardware test.
