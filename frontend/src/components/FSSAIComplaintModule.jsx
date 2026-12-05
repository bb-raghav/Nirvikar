import React, { useEffect, useRef, useState } from 'react';
import { AlertCircle, Check, ExternalLink, FileText, LoaderCircle, Mic, Paperclip, Send, Square } from 'lucide-react';

const API = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');
const PORTAL = 'https://foscos.fssai.gov.in/consumergrievance/';
const LANGUAGES = [
  { code: 'en-IN', label: 'English' },
  { code: 'hi-IN', label: 'हिन्दी' },
  { code: 'kn-IN', label: 'ಕನ್ನಡ' },
];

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
  } finally { await context.close(); }
}

function prettyField(key) {
  return key.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export default function FSSAIComplaintModule() {
  const [language, setLanguage] = useState(() => sessionStorage.getItem('nirvikar-complaint-language') || 'en-IN');
  const [session, setSession] = useState(null);
  const [resumeId] = useState(() => sessionStorage.getItem('nirvikar-complaint-session'));
  const [composer, setComposer] = useState('');
  const [draft, setDraft] = useState(null);
  const [approved, setApproved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const messagesEndRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const chunksRef = useRef([]);
  const fileInputRef = useRef(null);

  const requestJson = async (path, body, method = 'POST') => {
    const response = await fetch(`${API}/api/complaints${path}`, {
      method,
      headers: { 'Content-Type': 'application/json' },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(payload.detail || `Complaint request failed (${response.status}).`);
    return payload;
  };

  useEffect(() => {
    if (!resumeId || session) return;
    let cancelled = false;
    setBusy(true);
    requestJson(`/sessions/${resumeId}`, undefined, 'GET')
      .then((resumed) => {
        if (cancelled) return;
        setSession(resumed);
        if (resumed.complaint_draft) setDraft({ complaint_draft: resumed.complaint_draft, subject_line: resumed.extracted_details?.draft_subject_line || 'Food safety complaint draft' });
        if (resumed.status === 'approved_for_manual_submission') setApproved(true);
      })
      .catch((err) => { if (!cancelled) setError(`Could not restore your saved complaint: ${err.message}`); })
      .finally(() => { if (!cancelled) setBusy(false); });
    return () => { cancelled = true; };
  }, [resumeId, session]);

  useEffect(() => { messagesEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }); }, [session?.messages]);
  useEffect(() => () => mediaStreamRef.current?.getTracks().forEach((track) => track.stop()), []);

  const sendMessage = async (event) => {
    event?.preventDefault();
    const content = composer.trim();
    if (!content || busy) return;
    setBusy(true); setError(''); setNotice(''); setDraft(null); setApproved(false);
    try {
      const next = session
        ? await requestJson(`/sessions/${session.complaint_id}/messages`, { content })
        : await requestJson('/sessions', { description: content, preferred_language: language });
      if (!session) sessionStorage.setItem('nirvikar-complaint-session', next.complaint_id);
      setSession(next); setComposer('');
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  const skipQuestion = async () => {
    if (!session?.can_skip_current || busy) return;
    setBusy(true); setError(''); setDraft(null); setApproved(false);
    try { setSession(await requestJson(`/sessions/${session.complaint_id}/messages`, { skip_current: true })); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  const startRecording = async () => {
    setError('');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;
      const mimeType = MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : '';
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
      mediaRecorderRef.current = recorder; chunksRef.current = [];
      recorder.ondataavailable = (event) => event.data.size && chunksRef.current.push(event.data);
      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop()); mediaStreamRef.current = null;
        setBusy(true);
        try {
          const wav = await recordingToWav(new Blob(chunksRef.current, { type: recorder.mimeType || 'audio/webm' }));
          const data = new FormData(); data.append('file', wav, 'complaint-voice.wav'); data.append('language_code', language);
          const response = await fetch(`${API}/api/voice/transcribe`, { method: 'POST', body: data });
          const result = await response.json();
          if (!response.ok) throw new Error(result.detail || 'Could not transcribe the recording.');
          setComposer((previous) => [previous, result.transcript].filter(Boolean).join(' '));
          setNotice(`Voice transcribed in ${result.language_name || result.language_code}. Review it before sending.`);
        } catch (err) { setError(err.message); }
        finally { setBusy(false); }
      };
      recorder.start(); setRecording(true);
    } catch (err) {
      setError(err.name === 'NotAllowedError' ? 'Microphone access was denied. Allow it in your browser settings and try again.' : `Could not start the microphone: ${err.message}`);
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current?.state === 'recording') mediaRecorderRef.current.stop();
    setRecording(false);
  };

  const uploadEvidence = async (event) => {
    const files = Array.from(event.target.files || []);
    if (!files.length || !session) return;
    setBusy(true); setError(''); setNotice('');
    try {
      const data = new FormData(); files.forEach((file) => data.append('files', file));
      const response = await fetch(`${API}/api/complaints/sessions/${session.complaint_id}/evidence`, { method: 'POST', body: data });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || 'Evidence upload failed.');
      setSession(await requestJson(`/sessions/${session.complaint_id}`, undefined, 'GET'));
      setNotice(result.note); setDraft(null); setApproved(false);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); event.target.value = ''; }
  };

  const reviewEvidence = async (evidenceId, confirmed) => {
    setBusy(true); setError('');
    try {
      setSession(await requestJson(`/sessions/${session.complaint_id}/evidence/${evidenceId}/confirm`, { confirmed }));
      setNotice(confirmed ? 'Confirmed details were added to your complaint. Please review them.' : 'Suggested details dismissed.');
      setDraft(null); setApproved(false);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  const generateDraft = async () => {
    if (!session || busy) return;
    setBusy(true); setError(''); setNotice(''); setApproved(false);
    try { setDraft(await requestJson(`/sessions/${session.complaint_id}/draft`, {})); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  const approveDraft = async () => {
    if (!draft || busy) return;
    setBusy(true); setError(''); setNotice('');
    try {
      await requestJson(`/sessions/${session.complaint_id}/approve`, { complaint_draft: draft.complaint_draft });
      setApproved(true); setNotice('Draft approved. It has not been submitted to FSSAI.');
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  const reset = () => { setSession(null); sessionStorage.removeItem('nirvikar-complaint-session'); setComposer(''); setDraft(null); setApproved(false); setError(''); setNotice(''); };
  const selectLanguage = (value) => { setLanguage(value); sessionStorage.setItem('nirvikar-complaint-language', value); };

  const coreReady = session && (session.category === 'poor_hygiene' || session.extracted_details?.product_name) && session.extracted_details?.nature_of_issue;
  const progress = Math.round((session?.progress || 0) * 100);

  return <main className="mx-auto max-w-4xl space-y-5 px-4 py-7 animate-reveal">
    <header className="border-b border-border pb-4">
      <span className="rounded-full bg-crimson-bg px-3 py-1 text-xs font-bold text-crimson">FSSAI COMPLAINT ASSISTANCE</span>
      <div className="mt-3 flex flex-wrap items-end justify-between gap-3">
        <div><h1 className="font-editorial text-3xl font-bold text-olive">Let’s prepare your complaint</h1><p className="mt-1 max-w-2xl text-sm text-muted">Tell us what happened in your own words. NIRVIKAR helps organize the details; you review and submit it yourself.</p></div>
        <label className="text-xs font-semibold">Conversation language<select value={language} onChange={(event) => selectLanguage(event.target.value)} disabled={Boolean(session)} className="mt-1 block rounded-xl border border-border bg-alabaster px-3 py-2"><option value="en-IN">English</option><option value="hi-IN">हिन्दी</option><option value="kn-IN">ಕನ್ನಡ</option></select></label>
      </div>
    </header>

    {session && <section className="rounded-2xl border border-border bg-alabaster p-4" aria-label="Complaint progress">
      <div className="flex items-center justify-between gap-3 text-sm"><div><strong>{session.category_display}</strong><span className="ml-2 text-xs text-muted">{session.status.replaceAll('_', ' ')}</span></div><span className="font-mono text-xs text-muted">{progress}% details</span></div>
      <div className="mt-2 h-2 overflow-hidden rounded-full bg-linen"><div className="h-full rounded-full bg-olive transition-all" style={{ width: `${progress}%` }} /></div>
    </section>}

    {error && <p role="alert" className="flex items-start gap-2 rounded-xl bg-crimson-bg p-3 text-sm text-crimson"><AlertCircle size={18} className="mt-0.5 shrink-0" />{error}</p>}
    {notice && <p role="status" className="rounded-xl bg-sage-bg p-3 text-sm text-sage">{notice}</p>}

    <section className="overflow-hidden rounded-3xl border border-border bg-alabaster shadow-sm">
      <div className="flex items-center justify-between border-b border-border bg-linen/70 px-5 py-4"><div><h2 className="font-editorial text-lg font-bold text-olive">NIRVIKAR complaint assistant</h2><p className="text-xs text-muted">One question at a time · you can skip optional details</p></div>{session && <button type="button" onClick={reset} className="text-xs font-semibold text-olive underline">Start a new complaint</button>}</div>
      <div className="max-h-[48vh] min-h-56 space-y-3 overflow-y-auto p-4 sm:p-5" aria-live="polite">
        {!session && <div className="max-w-[88%] rounded-2xl rounded-tl-sm border border-border bg-linen p-4 text-sm">I can help you prepare a clear food safety complaint. What happened? Include anything you remember; you can use text or your voice.</div>}
        {session?.messages?.map((message, index) => <div key={`${message.created_at}-${index}`} className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}><div className={`max-w-[88%] whitespace-pre-wrap rounded-2xl p-3 text-sm ${message.role === 'user' ? 'rounded-tr-sm bg-olive text-white' : 'rounded-tl-sm border border-border bg-linen text-charcoal'}`}>{message.content}</div></div>)}
        <div ref={messagesEndRef} />
      </div>
      <form onSubmit={sendMessage} className="border-t border-border p-3 sm:p-4">
        <textarea value={composer} onChange={(event) => setComposer(event.target.value)} rows={3} maxLength={5000} disabled={busy} placeholder={session?.current_question ? 'Type your answer…' : session ? 'Add another detail (optional)…' : 'Describe the food safety issue…'} className="w-full resize-y rounded-2xl border border-border bg-white px-4 py-3 text-sm outline-none focus:border-olive focus:ring-2 focus:ring-olive/15" />
        <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={recording ? stopRecording : startRecording} disabled={busy} className={`inline-flex items-center gap-2 rounded-full border px-3 py-2 text-xs font-semibold disabled:opacity-50 ${recording ? 'border-crimson text-crimson' : 'border-border text-olive'}`}>
              {recording ? <><Square size={14} /> Stop recording</> : <><Mic size={14} /> Voice input</>}
            </button>
            {session && <><button type="button" onClick={() => fileInputRef.current?.click()} disabled={busy} className="inline-flex items-center gap-2 rounded-full border border-border px-3 py-2 text-xs font-semibold text-olive disabled:opacity-50"><Paperclip size={14} /> Add evidence</button><input ref={fileInputRef} type="file" multiple accept=".jpg,.jpeg,.png,.webp,.pdf" onChange={uploadEvidence} className="hidden" />{session.can_skip_current && <button type="button" onClick={skipQuestion} disabled={busy} className="rounded-full px-3 py-2 text-xs font-semibold text-muted underline disabled:opacity-50">Skip optional question</button>}</>}
          </div>
          <button disabled={busy || !composer.trim()} className="inline-flex items-center gap-2 rounded-full bg-apricot px-4 py-2.5 text-sm font-bold text-white disabled:opacity-50">{busy ? <LoaderCircle size={16} className="animate-spin" /> : <Send size={15} />}{busy ? 'Working…' : 'Send'}</button>
        </div>
      </form>
    </section>

    {session?.evidence_files?.length > 0 && <section className="space-y-3 rounded-3xl border border-border bg-alabaster p-5">
      <h2 className="font-editorial text-xl font-bold text-olive">Evidence and readable details</h2>
      {session.evidence_files.map((file) => <article key={file.evidence_id} className="rounded-2xl border border-border bg-linen p-4">
        <div className="flex flex-wrap items-center justify-between gap-2"><div className="flex items-center gap-2"><FileText size={17} className="text-olive" /><strong className="text-sm">{file.original_filename}</strong><span className="text-xs text-muted">{Math.ceil(file.size_bytes / 1024)} KB</span></div><span className="text-xs font-semibold text-muted">{file.confirmation_status}</span></div>
        {file.candidate_details && <div className="mt-3 space-y-2 text-xs"><p>{file.candidate_details.confirmation_note || (file.candidate_details.confidence === 'unavailable' ? 'No details were extracted. You can still attach this file.' : 'Check these visible details before using them. Visual observations are not a safety diagnosis.')}</p><div className="flex flex-wrap gap-2">{Object.entries(file.candidate_details).filter(([key, value]) => ['product_name', 'brand_or_manufacturer', 'purchase_date', 'batch_or_fssai_number', 'vendor_or_platform', 'visible_issue'].includes(key) && value).map(([key, value]) => <span key={key} className="rounded-full border border-border bg-white px-2.5 py-1"><b>{prettyField(key)}:</b> {value}</span>)}</div></div>}
        {file.confirmation_status === 'pending' && <div className="mt-3 flex gap-2"><button type="button" onClick={() => reviewEvidence(file.evidence_id, true)} disabled={busy || !Object.entries(file.candidate_details || {}).some(([key, value]) => ['product_name', 'brand_or_manufacturer', 'purchase_date', 'batch_or_fssai_number', 'vendor_or_platform', 'visible_issue'].includes(key) && value)} className="inline-flex items-center gap-1 rounded-full bg-olive px-3 py-2 text-xs font-bold text-white disabled:opacity-50"><Check size={14} /> Confirm details</button><button type="button" onClick={() => reviewEvidence(file.evidence_id, false)} disabled={busy} className="rounded-full border border-border px-3 py-2 text-xs font-semibold">Dismiss</button></div>}
      </article>)}
      <p className="text-xs text-muted">Files are stored privately by the backend. Visual text extraction is only a suggestion; verify it against the original.</p>
    </section>}

    {session && <section className="rounded-3xl border border-border bg-alabaster p-5">
      <div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="font-editorial text-xl font-bold text-olive">Complaint draft</h2><p className="mt-1 text-xs text-muted">Generate, review and edit the draft. Missing facts stay marked for you to fill in.</p></div><button type="button" onClick={generateDraft} disabled={busy || !coreReady} className="rounded-full bg-olive px-4 py-2.5 text-sm font-bold text-white disabled:opacity-50">{draft ? 'Regenerate draft' : 'Prepare draft'}</button></div>
      {!coreReady && <p className="mt-3 rounded-xl bg-amber-bg p-3 text-sm text-amber">Tell the assistant what food or product was involved before preparing the draft.</p>}
      {draft && <div className="mt-4 space-y-3"><label className="block text-sm font-semibold">{draft.subject_line}<textarea rows={12} value={draft.complaint_draft} onChange={(event) => setDraft({ ...draft, complaint_draft: event.target.value })} className="mt-2 w-full rounded-2xl border border-border bg-white p-4 text-sm font-normal leading-relaxed" /></label><div className="flex flex-wrap items-center gap-3"><button type="button" onClick={approveDraft} disabled={busy} className="rounded-full bg-apricot px-4 py-2.5 text-sm font-bold text-white disabled:opacity-50">Approve draft</button>{approved && <a href={PORTAL} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-2 rounded-full bg-olive px-4 py-2.5 text-sm font-bold text-white"><ExternalLink size={15} /> Continue to official FSSAI portal</a>}</div><p className="flex items-start gap-2 text-xs text-muted"><AlertCircle size={14} className="mt-0.5 shrink-0" />Approval saves your reviewed draft only. It does not submit anything to FSSAI. You must complete submission on their official portal.</p></div>}
    </section>}

    <p className="text-center text-xs text-muted">This tool helps prepare a complaint and does not provide legal or food-safety certification. The final submission is completed by you on the official FSSAI portal.</p>
  </main>;
}
