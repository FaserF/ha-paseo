"""Component-level Home Assistant mocks (conversation, STT, TTS, image)."""

import sys
import types
from dataclasses import dataclass
from typing import Any
from unittest.mock import MagicMock

from ha_mock_helpers import MockEntity, mock_submodule


def register_component_mocks() -> None:
    """Register conversation, STT, TTS, and image mocks."""
    # Conversation module
    conv_module = sys.modules["homeassistant.components.conversation"]


    class MockConversationEntity(MockEntity):
        _attr_supported_features = 1


    conv_module.ConversationEntity = MockConversationEntity
    conv_module.ConversationEntityFeature = types.SimpleNamespace(CONTROL=1)


    @dataclass
    class MockConversationInput:
        text: str
        context: Any = None
        conversation_id: str | None = None
        device_id: str | None = None
        language: str = "en"
        agent_id: str | None = None


    conv_module.ConversationInput = MockConversationInput


    @dataclass
    class MockConversationResult:
        response: Any
        conversation_id: str | None = None


    conv_module.ConversationResult = MockConversationResult


    class MockIntentResponse:
        def __init__(self, language: str = "en") -> None:
            self.language = language
            self.speech: dict[str, Any] = {"plain": {"speech": ""}}

        def async_set_speech(self, speech: str) -> None:
            self.speech = {"plain": {"speech": speech}}


    conv_module.intent = types.SimpleNamespace(IntentResponse=MockIntentResponse)
    mock_submodule("homeassistant.helpers.intent")
    sys.modules["homeassistant.helpers.intent"].IntentResponse = MockIntentResponse

    # STT Module
    stt_mod = sys.modules["homeassistant.components.stt"]


    class MockSpeechToTextEntity(MockEntity):
        pass


    @dataclass
    class MockSpeechResult:
        text: str
        result: Any


    stt_mod.SpeechToTextEntity = MockSpeechToTextEntity
    stt_mod.SpeechMetadata = MagicMock
    stt_mod.SpeechResult = MockSpeechResult
    stt_mod.SpeechResultState = types.SimpleNamespace(SUCCESS="success", ERROR="error")
    stt_mod.AudioFormats = types.SimpleNamespace(WAV="wav", OGG="ogg")
    stt_mod.AudioCodecs = types.SimpleNamespace(PCM="pcm", OPUS="opus")
    stt_mod.AudioBitRates = types.SimpleNamespace(BITRATE_16=16, BITRATE_32=32)
    stt_mod.AudioSampleRates = types.SimpleNamespace(
        SAMPLERATE_8000=8000,
        SAMPLERATE_16000=16000,
        SAMPLERATE_44100=44100,
        SAMPLERATE_48000=48000,
    )
    stt_mod.AudioChannels = types.SimpleNamespace(CHANNEL_MONO=1, CHANNEL_STEREO=2)

    # TTS Module
    tts_mod = sys.modules["homeassistant.components.tts"]


    class MockTextToSpeechEntity(MockEntity):
        pass


    tts_mod.TextToSpeechEntity = MockTextToSpeechEntity
    tts_mod.TtsAudioType = Any

    # Image Module
    img_mod = sys.modules["homeassistant.components.image"]


    class MockImageEntity(MockEntity):
        def __init__(self, hass: Any = None) -> None:
            super().__init__()
            self.hass = hass


    img_mod.ImageEntity = MockImageEntity

