import React, { useRef, useState } from 'react';
import { Mic, Square, Volume2 } from 'lucide-react';

export default function VoiceAssistantModule() {
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [sourceLanguage, setSourceLanguage] = useState('unknown');
  const [targetLanguage, setTargetLanguage] = useState('en-IN');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);

  const startRecording = async () => {
    setError('');
    setResult(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mimeType = MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : '';
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
      recorderRef.current = recorder;
      chunksRef.current = [];
      recorder.ondataavailable = (event) => event.data.size && chunksRef.current.push(event.data);
      recorder.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
        sendRecording(new Blob(chunksRef.current, { type: recorder.mimeType || 'audio/webm' }));
      };
      recorder.start();
      setRecording(true);
    } catch (err) {
      setError(err.name === 'NotAllowedError' ? 'Microphone permission was denied. Allow microphone access in your browser and try again.' : `Could not access microphone: ${err.message}`);
    }
  };

  const stopRecording = () => {
    if (recorderRef.current?.state === 'recording') recorderRef.current.stop();
    setRecording(false);
    setBusy(true);
  };

  const sendRecording = async (blob) => {
    const body = new FormData();
    body.append('file', blob, 'voice.webm');
    body.append('source_language', sourceLanguage);
    body.append('target_language', targetLanguage);
    try {
      const response = await fetch('/api/assistant/voice', { method: 'POST', body });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Voice assistant request failed.');
      setResult(data);
    } catch (err) {
      setError(`${err.message} Check that the backend and Sarvam/Gemini keys are configured.`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="max-w-4xl mx-auto px-4 py-10">
      <div className="bg-alabaster border border-border rounded-3xl p-6 sm:p-9 space-y-5">
        <div>
          <span className="px-3 py-1 rounded-full bg-apricot-light text-charcoal text-xs font-bold">NIRVIKAR VOICE</span>
          <h1 className="font-editorial font-bold text-3xl text-olive mt-3">Ask about food, by voice</h1>
          <p className="text-sm text-muted mt-2">Record a question in English, Hindi, or Kannada. Your audio is sent to the configured voice assistant for transcription and a spoken reply.</p>
        </div>
        <div className="grid sm:grid-cols-2 gap-3">
          <label className="text-xs font-semibold">Spoken language<select className="block w-full mt-1 bg-linen border border-border rounded-xl px-3 py-2" value={sourceLanguage} onChange={(e) => setSourceLanguage(e.target.value)}><option value="unknown">Auto detect</option><option value="en-IN">English</option><option value="hi-IN">Hindi</option><option value="kn-IN">Kannada</option></select></label>
          <label className="text-xs font-semibold">Reply language<select className="block w-full mt-1 bg-linen border border-border rounded-xl px-3 py-2" value={targetLanguage} onChange={(e) => setTargetLanguage(e.target.value)}><option value="en-IN">English</option><option value="hi-IN">Hindi</option><option value="kn-IN">Kannada</option></select></label>
        </div>
        <button onClick={recording ? stopRecording : startRecording} disabled={busy} className={`inline-flex items-center gap-2 rounded-full px-5 py-3 text-sm font-bold text-white disabled:opacity-50 ${recording ? 'bg-crimson' : 'bg-olive'}`}>
          {recording ? <><Square className="w-4 h-4" /> Stop &amp; ask</> : <><Mic className="w-4 h-4" /> {busy ? 'Processing…' : 'Start recording'}</>}
        </button>
        {error && <p role="alert" className="text-sm text-crimson">{error}</p>}
        {result && <div className="rounded-2xl bg-linen border border-border p-4 space-y-3"><p className="text-xs uppercase font-bold tracking-wide text-muted">You said</p><p className="text-sm">{result.transcript}</p><p className="text-xs uppercase font-bold tracking-wide text-muted">NIRVIKAR replied</p><p className="text-sm">{result.response_text}</p><audio controls className="w-full" src={`data:${result.audio_mime_type};base64,${result.audio_base64}`} /><span className="inline-flex items-center gap-1 text-[11px] text-muted"><Volume2 className="w-3 h-3" />{result.mock_mode ? 'Demo response' : 'Voice response ready'}</span></div>}
      </div>
    </section>
  );
}
