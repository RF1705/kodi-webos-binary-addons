#!/usr/bin/env python3
"""Apply experimental Cobalt-inspired Starfish v2 compatibility to pinned Kodi RC2."""
import sys
from pathlib import Path

root = Path(sys.argv[1]) / "xbmc/cores/VideoPlayer"
cpp_patches = [
    (
        '''  if (winSystem->SupportsExportedWindow())
  {''',
        '''  // Only clear non-DV playback on old, ACB-only firmware uses the v2 path.
  const bool legacyLoad = m_webOSVersion < 5 && !winSystem->SupportsExportedWindow() &&
                          !videoHint.cryptoSession && !audioHint.cryptoSession &&
                          videoHint.hdrType != StreamHdrType::HDR_TYPE_DOLBYVISION;
  m_legacyStarfish = legacyLoad;
  m_legacyCallbackCount = 0;
  if (winSystem->SupportsExportedWindow())
  {''',
    ),
    (
        '''  p["option"]["transmission"]["contentsType"] = "LIVE";
  p["option"]["transmission"]["trickType"] = "client-side";
  p["option"]["seekMode"] = "keep-rate";
  p["option"]["useDroppedFrameEvent"] = true;
  p["option"]["externalStreamingInfo"]["streamQualityInfo"] = true;
  p["option"]["externalStreamingInfo"]["streamQualityInfoNonFlushable"] = true;
  p["option"]["externalStreamingInfo"]["streamQualityInfoCorruptedFrame"] = true;''',
        '''  p["option"]["transmission"]["trickType"] = "client-side";
  p["option"]["seekMode"] = "keep-rate";
  if (legacyLoad)
  {
    // Match Cobalt shared A/V's BUFFERSTREAM contract, not its application ID.
    contents["provider"] = "Chrome";
    p["option"]["queryPosition"] = false;
    p["option"]["needAudio"] = audioHint.codec != AV_CODEC_ID_NONE;
    p["option"]["forcedPrerollOnPause"] = true;
    p["option"]["externalStreamingInfo"]["restartStreaming"] = false;
    p["option"]["externalStreamingInfo"]["totalStreamSize"] = 256;
  }
  else
  {
    p["option"]["transmission"]["contentsType"] = "LIVE";
    p["option"]["useDroppedFrameEvent"] = true;
    p["option"]["externalStreamingInfo"]["streamQualityInfo"] = true;
    p["option"]["externalStreamingInfo"]["streamQualityInfoNonFlushable"] = true;
    p["option"]["externalStreamingInfo"]["streamQualityInfoCorruptedFrame"] = true;
  }''',
    ),
    (
        '''  esInfo["pauseAtDecodeTime"] = true;''',
        '''  esInfo["pauseAtDecodeTime"] = !legacyLoad;''',
    ),
    (
        '''  if (videoHint.fpsrate && videoHint.fpsscale)
  {
    esInfo["videoFpsValue"]''',
        '''  if (!legacyLoad && videoHint.fpsrate && videoHint.fpsscale)
  {
    esInfo["videoFpsValue"]''',
    ),
    (
        '''  bufferingCtrInfo["preBufferByte"] = PRE_BUFFER_BYTES;
  bufferingCtrInfo["bufferMinLevel"] = MIN_BUFFER_LEVEL;
  bufferingCtrInfo["bufferMaxLevel"] = MAX_BUFFER_LEVEL;
  bufferingCtrInfo["qBufferLevelVideo"] = MAX_QUEUE_BUFFER_LEVEL;
  bufferingCtrInfo["srcBufferLevelVideo"]["minimum"] = MIN_SRC_BUFFER_LEVEL_VIDEO;
  bufferingCtrInfo["srcBufferLevelVideo"]["maximum"] = MAX_SRC_BUFFER_LEVEL_VIDEO;
  bufferingCtrInfo["qBufferLevelAudio"] = MAX_QUEUE_BUFFER_LEVEL;
  bufferingCtrInfo["srcBufferLevelAudio"]["minimum"] = MIN_SRC_BUFFER_LEVEL_AUDIO;
  bufferingCtrInfo["srcBufferLevelAudio"]["maximum"] = MAX_SRC_BUFFER_LEVEL_AUDIO;''',
        '''  if (!legacyLoad)
  {
    bufferingCtrInfo["preBufferByte"] = PRE_BUFFER_BYTES;
    bufferingCtrInfo["bufferMinLevel"] = MIN_BUFFER_LEVEL;
    bufferingCtrInfo["bufferMaxLevel"] = MAX_BUFFER_LEVEL;
    bufferingCtrInfo["qBufferLevelVideo"] = MAX_QUEUE_BUFFER_LEVEL;
    bufferingCtrInfo["qBufferLevelAudio"] = MAX_QUEUE_BUFFER_LEVEL;
  }
  bufferingCtrInfo["srcBufferLevelVideo"]["minimum"] = legacyLoad ? 1024 : MIN_SRC_BUFFER_LEVEL_VIDEO;
  bufferingCtrInfo["srcBufferLevelVideo"]["maximum"] = MAX_SRC_BUFFER_LEVEL_VIDEO;
  bufferingCtrInfo["srcBufferLevelAudio"]["minimum"] = legacyLoad ? 1024 : MIN_SRC_BUFFER_LEVEL_AUDIO;
  bufferingCtrInfo["srcBufferLevelAudio"]["maximum"] = legacyLoad ? 1048576 : MAX_SRC_BUFFER_LEVEL_AUDIO;''',
    ),
    (
        '''  if (GetMaxVideoResolution(ms_codecMap.at(videoHint.codec).data(), maxWidth, maxHeight,
                            maxFramerate))''',
        '''  if (legacyLoad)
  {
    // Do not call the newer firmware capability-query ABI on this device.
    // Use the known stream dimensions instead of advertising unsupported sizes.
    p["option"]["adaptiveStreaming"]["audioOnly"] = false;
    p["option"]["adaptiveStreaming"]["adaptiveResolution"] = true;
    p["option"]["adaptiveStreaming"]["maxWidth"] = videoHint.width;
    p["option"]["adaptiveStreaming"]["maxHeight"] = videoHint.height;
    p["option"]["adaptiveStreaming"]["maxFrameRate"] = 60;
  }
  else if (GetMaxVideoResolution(ms_codecMap.at(videoHint.codec).data(), maxWidth, maxHeight,
                                 maxFramerate))''',
    ),
    (
        '''  CLog::LogFC(LOGDEBUG, LOGVIDEO, "Sending Load payload {}", payload);
  if (!m_mediaAPIs->Load(payload.c_str(), &CMediaPipelineWebOS::PlayerCallback, this))''',
        '''  if (legacyLoad)
  {
    const auto buffer = static_cast<CStarfishVideoBuffer*>(m_picture.videoBuffer);
    const auto& acb = buffer->GetAcbHandle();
    CLog::LogF(LOGINFO, "PJTR compatibility v2 (webOS {}): notifyForeground done, ACB={}",
               m_webOSVersion, acb ? acb->Id() : 0);
    if (acb)
    {
      const char* mediaId = m_mediaAPIs->getMediaID();
      if (mediaId && *mediaId)
      {
        CLog::LogF(LOGINFO, "PJTR v2: registering ACB media ID before Load");
        AcbAPI_setMediaId(acb->Id(), mediaId);
      }
      else
        CLog::LogF(LOGWARNING, "PJTR v2: media ID unavailable before Load");
    }
    CLog::LogF(LOGINFO, "PJTR v2: calling Load payload {}", payload);
  }
  else
    CLog::LogFC(LOGDEBUG, LOGVIDEO, "Sending Load payload {}", payload);
  const bool loadAccepted =
      m_mediaAPIs->Load(payload.c_str(), &CMediaPipelineWebOS::PlayerCallback, this);
  if (legacyLoad)
    CLog::LogF(LOGINFO, "PJTR v2: Load returned {}", loadAccepted);
  if (!loadAccepted)''',
    ),
    (
        '''  SetHDR(videoHint);

  double fps''',
        '''  if (legacyLoad)
    CLog::LogF(LOGINFO, "PJTR v2: configuring HDR and renderer");
  SetHDR(videoHint);

  double fps''',
    ),
    (
        '''  if (!m_pipeline)
    return false;

  return GetQueuedBytes(StreamType::AUDIO) > 0;''',
        '''  if (m_legacyStarfish)
    return m_loaded && m_audioHint.codec != AV_CODEC_ID_NONE &&
           (GetQueuedBytes(StreamType::AUDIO) > 0 || m_fedAudioPts.load() > m_pts.load());
  if (!m_pipeline)
    return false;

  return GetQueuedBytes(StreamType::AUDIO) > 0;''',
    ),
    (
        '''  if (!m_pipeline)
    return false;

  return GetQueuedBytes(StreamType::VIDEO) > 0;''',
        '''  if (m_legacyStarfish)
    return m_loaded &&
           (GetQueuedBytes(StreamType::VIDEO) > 0 || m_fedVideoPts.load() > m_pts.load());
  if (!m_pipeline)
    return false;

  return GetQueuedBytes(StreamType::VIDEO) > 0;''',
    ),
    (
        '''  if (!m_pipeline)
    return 0;

  const unsigned int level = GetQueueLevel(StreamType::AUDIO);''',
        '''  if (!m_pipeline && !(m_legacyStarfish && m_loaded))
    return 0;

  const unsigned int level = GetQueueLevel(StreamType::AUDIO);''',
    ),
    (
        '''  if (m_pipeline)
  {
    const unsigned int level = GetQueueLevel(StreamType::VIDEO);''',
        '''  if (m_pipeline || (m_legacyStarfish && m_loaded))
  {
    const unsigned int level = GetQueueLevel(StreamType::VIDEO);''',
    ),
    (
        '''    auto player = static_cast<mediapipeline::CustomPlayer*>(m_mediaAPIs->player.get());
    auto pipeline = static_cast<mediapipeline::CustomPipeline*>(player->getPipeline().get());
    if (!m_mediaAPIs->setTimeToDecode(payload.c_str()))
    {
      CLog::LogF(LOGERROR, "setTimeToDecode failed");
      if (m_webOSVersion < 11)
      {
        MEDIA_CUSTOM_CONTENT_INFO_T contentInfo;
        pipeline->loadSpi_getInfo(&contentInfo);
        contentInfo.ptsToDecode = pts.count();
        pipeline->setContentInfo(MEDIA_CUSTOM_SRC_TYPE_ES, &contentInfo);
      }
    }

    pipeline->sendSegmentEvent();''',
        '''    if (m_legacyStarfish)
    {
      // Cobalt uses the public API without dereferencing private LG objects.
      // Continue if old firmware rejects this operation; seek may be inaccurate.
      const bool accepted = m_mediaAPIs->setTimeToDecode(payload.c_str());
      CLog::LogF(LOGINFO, "PJTR v2: setTimeToDecode returned {}", accepted);
    }
    else
    {
      auto player = static_cast<mediapipeline::CustomPlayer*>(m_mediaAPIs->player.get());
      auto pipeline = static_cast<mediapipeline::CustomPipeline*>(player->getPipeline().get());
      if (!m_mediaAPIs->setTimeToDecode(payload.c_str()))
      {
        CLog::LogF(LOGERROR, "setTimeToDecode failed");
        if (m_webOSVersion < 11)
        {
          MEDIA_CUSTOM_CONTENT_INFO_T contentInfo;
          pipeline->loadSpi_getInfo(&contentInfo);
          contentInfo.ptsToDecode = pts.count();
          pipeline->setContentInfo(MEDIA_CUSTOM_SRC_TYPE_ES, &contentInfo);
        }
      }
      pipeline->sendSegmentEvent();
    }''',
    ),
    (
        '''  // Adjust event type for older webOS versions
  if (m_webOSVersion < 5 && type > PF_EVENT_TYPE_STR_STATE_UPDATE__ENDOFSTREAM)
    type += 2;''',
        '''  // Keep Kodi's existing legacy event-number translation. Log a bounded raw trace.
  const int rawType = type;
  if (m_webOSVersion < 5 && type > PF_EVENT_TYPE_STR_STATE_UPDATE__ENDOFSTREAM)
    type += 2;
  if (m_legacyStarfish && m_legacyCallbackCount.fetch_add(1, std::memory_order_relaxed) < 40)
    CLog::LogF(LOGINFO, "PJTR v2: callback raw={} mapped={} value={}", rawType, type, numValue);''',
    ),
    (
        '''      const auto player = static_cast<mediapipeline::CustomPlayer*>(m_mediaAPIs->player.get());
      const auto pipeline =
          static_cast<mediapipeline::CustomPipeline*>(player->getPipeline().get());
      m_pipeline = pipeline->GetGStreamerElements(
          {0, MIN_SRC_BUFFER_LEVEL_VIDEO, MAX_SRC_BUFFER_LEVEL_VIDEO, MAX_BUFFER_LEVEL});''',
        '''      if (m_legacyStarfish)
      {
        m_pipeline = nullptr;
        CLog::LogF(LOGINFO, "PJTR v2: LOADCOMPLETED, skipping private pipeline access");
      }
      else
      {
        const auto player = static_cast<mediapipeline::CustomPlayer*>(m_mediaAPIs->player.get());
        const auto pipeline =
            static_cast<mediapipeline::CustomPipeline*>(player->getPipeline().get());
        m_pipeline = pipeline->GetGStreamerElements(
            {0, MIN_SRC_BUFFER_LEVEL_VIDEO, MAX_SRC_BUFFER_LEVEL_VIDEO, MAX_BUFFER_LEVEL});
      }''',
    ),
    (
        '''        AcbAPI_setMediaId(acb->Id(), m_mediaAPIs->getMediaID());''',
        '''        // Repeat after Load in case the firmware assigns the media ID late.
        if (!m_legacyStarfish)
          AcbAPI_setMediaId(acb->Id(), m_mediaAPIs->getMediaID());
        else if (const char* mediaId = m_mediaAPIs->getMediaID(); mediaId && *mediaId)
          AcbAPI_setMediaId(acb->Id(), mediaId);''',
    ),
    (
        '''      if (!m_mediaAPIs->Play())
        CLog::LogF(LOGERROR, "Failed to play");
      m_loaded = true;''',
        '''      if (m_legacyStarfish)
        CLog::LogF(LOGINFO, "PJTR v2: calling Play after LOADCOMPLETED");
      if (!m_mediaAPIs->Play())
        CLog::LogF(LOGERROR, "Failed to play");
      m_loaded = true;''',
    ),
]
header_patches = [
    (
        '''  unsigned int m_webOSVersion{4};''',
        '''  unsigned int m_webOSVersion{4};
  std::atomic<bool> m_legacyStarfish{false};
  std::atomic<unsigned int> m_legacyCallbackCount{0};''',
    ),
]

def patched(path, patches):
    text = path.read_text()
    for old, new in patches:
        if text.count(old) != 1:
            raise SystemExit(f"Unexpected source: expected exactly one marker in {path}: {old[:80]}")
        text = text.replace(old, new, 1)
    return text

cpp = root / "MediaPipelineWebOS.cpp"
header = root / "MediaPipelineWebOS.h"
# Validate both files before modifying either.
cpp_text = patched(cpp, cpp_patches)
header_text = patched(header, header_patches)
cpp.write_text(cpp_text)
header.write_text(header_text)
print("Applied experimental legacy Starfish v2 patch")
