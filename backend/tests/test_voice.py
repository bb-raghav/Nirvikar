def test_list_languages(client):
    res = client.get("/api/voice/languages?priority_only=true")
    assert res.status_code == 200
    codes = {item["code"] for item in res.json()}
    assert codes == {"en-IN", "hi-IN", "kn-IN"}


def test_transcribe_endpoint(client):
    res = client.post(
        "/api/voice/transcribe",
        files={"file": ("sample.wav", b"dummy-audio-bytes", "audio/wav")},
        data={"language_code": "hi-IN"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["language_code"] == "hi-IN"
    assert data["mock_mode"] is True
    assert len(data["transcript"]) > 0


def test_speak_endpoint(client):
    res = client.post(
        "/api/voice/speak",
        json={"text": "Namaste! Check the expiry date.", "language_code": "hi-IN"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["language_code"] == "hi-IN"
    assert data["audio_mime_type"] == "audio/wav"
    assert len(data["audio_base64"]) > 10


def test_translate_endpoint(client):
    res = client.post(
        "/api/voice/translate",
        json={
            "text": "Check the FSSAI license number.",
            "source_language_code": "en-IN",
            "target_language_code": "kn-IN",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["target_language_code"] == "kn-IN"
    assert "translated_text" in data
