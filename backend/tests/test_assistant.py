from app.core.config import get_settings


def test_assistant_chat_mock_mode(client):
    res = client.post(
        "/api/assistant/chat",
        json={
            "message": "What does high sodium mean on a food label?",
            "preferred_language": "hi-IN",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["language_used"] == "hi-IN"
    assert data["language_name"] == "Hindi"
    assert data["mock_mode"] is True
    assert "response" in data


def test_assistant_chat_requires_key_when_mock_disabled(client, monkeypatch):
    monkeypatch.setenv("ENABLE_MOCK_FALLBACK", "false")
    get_settings.cache_clear()
    res = client.post(
        "/api/assistant/chat",
        json={"message": "Explain trans fat", "preferred_language": "en-IN"},
    )
    assert res.status_code == 503
    assert "GEMINI_API_KEY" in res.json()["detail"]


def test_voice_assistant_pipeline_mock_mode(client):
    res = client.post(
        "/api/assistant/voice",
        files={"file": ("query.wav", b"RIFF....WAVEfmt ", "audio/wav")},
        data={"source_language": "kn-IN", "target_language": "kn-IN"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["target_language_code"] == "kn-IN"
    assert len(data["audio_base64"]) > 10
    assert data["audio_mime_type"] == "audio/wav"
    assert data["mock_mode"] is True
