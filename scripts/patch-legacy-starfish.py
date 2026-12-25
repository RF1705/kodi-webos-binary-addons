#!/usr/bin/env python3
"""Apply a narrowly scoped experimental Starfish patch to pinned Kodi RC2."""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "xbmc/cores/VideoPlayer/MediaPipelineWebOS.cpp"
text = path.read_text()
patches = [
  [
    "  if (winSystem->SupportsExportedWindow())\n  {",
    "  // Experimental compatibility path: old webOS uses ACB instead of an exported window.\n  // Leave newer devices, protected streams and Dolby Vision untouched.\n  const bool legacyLoad = m_webOSVersion < 5 && !winSystem->SupportsExportedWindow() &&\n                          !videoHint.cryptoSession && !audioHint.cryptoSession &&\n                          videoHint.hdrType != StreamHdrType::HDR_TYPE_DOLBYVISION;\n  if (winSystem->SupportsExportedWindow())\n  {"
  ],
  [
    "  p[\"option\"][\"transmission\"][\"trickType\"] = \"client-side\";\n  p[\"option\"][\"seekMode\"] = \"keep-rate\";\n  p[\"option\"][\"useDroppedFrameEvent\"] = true;\n  p[\"option\"][\"externalStreamingInfo\"][\"streamQualityInfo\"] = true;\n  p[\"option\"][\"externalStreamingInfo\"][\"streamQualityInfoNonFlushable\"] = true;\n  p[\"option\"][\"externalStreamingInfo\"][\"streamQualityInfoCorruptedFrame\"] = true;",
    "  if (legacyLoad)\n  {\n    // Match the older Starfish load contract for clear, non-DV playback.\n    p[\"option\"][\"seekMode\"] = \"late_Iframe\";\n  }\n  else\n  {\n    p[\"option\"][\"transmission\"][\"trickType\"] = \"client-side\";\n    p[\"option\"][\"seekMode\"] = \"keep-rate\";\n    p[\"option\"][\"useDroppedFrameEvent\"] = true;\n    p[\"option\"][\"externalStreamingInfo\"][\"streamQualityInfo\"] = true;\n    p[\"option\"][\"externalStreamingInfo\"][\"streamQualityInfoNonFlushable\"] = true;\n    p[\"option\"][\"externalStreamingInfo\"][\"streamQualityInfoCorruptedFrame\"] = true;\n  }"
  ],
  [
    "  if (GetMaxVideoResolution(ms_codecMap.at(videoHint.codec).data(), maxWidth, maxHeight,\n                            maxFramerate))",
    "  if (legacyLoad)\n  {\n    // Use the actual stream dimensions already supplied in esInfo.\n    // Avoid the optional adaptive-resolution capability query and payload.\n  }\n  else if (GetMaxVideoResolution(ms_codecMap.at(videoHint.codec).data(), maxWidth, maxHeight,\n                                 maxFramerate))"
  ],
  [
    "  CLog::LogFC(LOGDEBUG, LOGVIDEO, \"Sending Load payload {}\", payload);\n  if (!m_mediaAPIs->Load(payload.c_str(), &CMediaPipelineWebOS::PlayerCallback, this))",
    "  if (legacyLoad)\n    CLog::LogF(LOGINFO, \"PJTR compatibility v1 (webOS {}): Load payload {}\", m_webOSVersion,\n               payload);\n  else\n    CLog::LogFC(LOGDEBUG, LOGVIDEO, \"Sending Load payload {}\", payload);\n  if (!m_mediaAPIs->Load(payload.c_str(), &CMediaPipelineWebOS::PlayerCallback, this))"
  ]
]
for old, new in patches:
    if text.count(old) != 1:
        raise SystemExit(f"Unexpected source: expected exactly one marker in {path}: {old[:80]}")
    text = text.replace(old, new, 1)
path.write_text(text)
print(f"Applied experimental legacy Starfish patch to {path}")
