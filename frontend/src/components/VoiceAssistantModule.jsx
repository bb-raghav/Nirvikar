import React, { useEffect, useRef, useState } from 'react';
import { Mic, Square, Volume2, X } from 'lucide-react';
import LanguageSearchSelect, { useSupportedLanguages } from './LanguageSearchSelect';

async function recordingToWav(blob) {
  const AudioContextClass = window.AudioContext || window.webkitAudioContext;
  if (!AudioContextClass) throw new Error('Audio conversion is not supported in this browser.');
  const context = new AudioContextClass();
  try {
    const audio = await context.decodeAudioData(await blob.arrayBuffer());
    const channels = Math.min(audio.numberOfChannels, 2);
    const frames = audio.length;
    const wav = new ArrayBuffer(44 + frames * channels * 2);
    const view = new DataView(wav);
    const write = (offset, value) => [...value].forEach((c, i) => view.setUint8(offset + i, c.charCodeAt(0)));
    write(0, 'RIFF'); view.setUint32(4, wav.byteLength - 8, true); write(8, 'WAVE');
    write(12, 'fmt '); view.setUint32(16, 16, true); view.setUint16(20, 1, true);
    view.setUint16(22, channels, true); view.setUint32(24, audio.sampleRate, true);
    view.setUint32(28, audio.sampleRate * channels * 2, true); view.setUint16(32, channels * 2, true);
    view.setUint16(34, 16, true); write(36, 'data'); view.setUint32(40, frames * channels * 2, true);
    const samples = Array.from({ length: channels }, (_, i) => audio.getChannelData(i));
    let offset = 44;
    for (let frame = 0; frame < frames; frame++) for (let channel = 0; channel < channels; channel++) {
      const sample = Math.max(-1, Math.min(1, samples[channel][frame]));
      view.setInt16(offset, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true);
      offset += 2;
    }
    return new Blob([wav], { type: 'audio/wav' });
  } finally {
    await context.close();
  }
}

export default function VoiceAssistantModule() {
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [sourceLanguage, setSourceLanguage] = useState('unknown');
  const [targetLanguage, setTargetLanguage] = useState('auto');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [open, setOpen] = useState(false);
  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const audioRef = useRef(null);
  const [playbackMessage, setPlaybackMessage] = useState('');
  const supportedLanguages = useSupportedLanguages();
  const spokenLanguages = [{ code: 'unknown', name: 'Detect automatically', native: 'Auto', priority: true }, ...supportedLanguages];
  const replyLanguages = [{ code: 'auto', name: 'Same as spoken', native: 'Auto', priority: true }, ...supportedLanguages];

  useEffect(() => {
    if (!result?.audio_base64 || !audioRef.current) return;
    audioRef.current.play()
      .then(() => setPlaybackMessage('Playing response…'))
      .catch(() => setPlaybackMessage('Your browser blocked autoplay. Tap Play to hear the reply.'));
  }, [result]);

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
    try {
      const wav = await recordingToWav(blob);
      body.append('file', wav, 'voice.wav');
      body.append('source_language', sourceLanguage);
      if (targetLanguage !== 'auto') body.append('target_language', targetLanguage);
      const response = await fetch('/api/assistant/voice', { method: 'POST', body });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Voice assistant request failed.');
      setResult(data);
    } catch (err) {
      setError(`${err.message} Check microphone access, supported audio playback, and backend Sarvam/Gemini keys.`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <button type="button" onClick={() => { setOpen(true); if (!recording && !busy) startRecording(); }} aria-label="Start voice assistant" title="Talk to NIRVIKAR" className="fixed z-50 bottom-20 right-5 lg:bottom-6 lg:right-6 w-14 h-14 rounded-full bg-olive text-white shadow-xl grid place-items-center hover:bg-olive-dark focus:outline-none focus:ring-4 focus:ring-apricot/50"><Mic className="w-6 h-6" /></button>
      {open && <section className="fixed z-50 bottom-36 right-4 lg:bottom-24 lg:right-6 w-[min(92vw,400px)] max-h-[70vh] overflow-y-auto">
      <div className="bg-alabaster border border-border rounded-3xl p-5 shadow-2xl space-y-4">
        <div className="flex justify-between items-start gap-3"><div>
          <span className="px-3 py-1 rounded-full bg-apricot-light text-charcoal text-xs font-bold">NIRVIKAR VOICE</span>
          <h1 className="font-editorial font-bold text-xl text-olive mt-2">Ask by voice</h1>
          <p className="text-xs text-muted mt-1">Choose from supported Indian languages or let NIRVIKAR detect your speech.</p>
        </div>
        <button type="button" onClick={() => setOpen(false)} aria-label="Close voice assistant" className="p-2 rounded-full hover:bg-linen"><X className="w-4 h-4" /></button></div>
        <div className="grid sm:grid-cols-2 gap-3">
          <label className="text-xs font-semibold">Spoken language<LanguageSearchSelect className="mt-1" languages={spokenLanguages} value={sourceLanguage} onChange={setSourceLanguage} label="Search spoken language" /></label>
          <label className="text-xs font-semibold">Reply language<LanguageSearchSelect className="mt-1" languages={replyLanguages} value={targetLanguage} onChange={setTargetLanguage} label="Search reply language" /></label>
        </div>
        <button onClick={recording ? stopRecording : startRecording} disabled={busy} className={`inline-flex items-center gap-2 rounded-full px-5 py-3 text-sm font-bold text-white disabled:opacity-50 ${recording ? 'bg-crimson' : 'bg-olive'}`}>
          {recording ? <><Square className="w-4 h-4" /> Stop &amp; ask</> : <><Mic className="w-4 h-4" /> {busy ? 'Processing…' : 'Start recording'}</>}
        </button>
        {error && <p role="alert" className="text-sm text-crimson">{error}</p>}
        {result && <div className="rounded-2xl bg-linen border border-border p-4 space-y-3"><p className="text-xs uppercase font-bold tracking-wide text-muted">You said · {result.detected_language_code}</p><p className="text-sm">{result.transcript}</p><p className="text-xs uppercase font-bold tracking-wide text-muted">NIRVIKAR replied · {result.target_language_code}</p><p className="text-sm">{result.response_text}</p><audio ref={audioRef} controls autoPlay className="w-full" src={`data:${result.audio_mime_type};base64,${result.audio_base64}`} onPlay={() => setPlaybackMessage('Playing response…')} onEnded={() => setPlaybackMessage('Reply finished.')} /><span className="inline-flex items-center gap-1 text-[11px] text-muted"><Volume2 className="w-3 h-3" />{playbackMessage || 'Starting audio…'}{result.mock_mode ? ' · demo response' : ''}</span></div>}
      </div>
    </section>}
    </>
  );
}
