import React, { useEffect, useRef, useState } from 'react';
import {
  Plus, Trash2, Send, Paperclip, Mic, MicOff, Volume2, Copy, Check,
  RotateCcw, PanelRightClose, PanelRightOpen, BookOpen, Search, X, ChevronDown, ChevronRight, Pencil,
} from 'lucide-react';
import { api, extractError } from '../services/api';
import { MarkdownLite } from '../components/MarkdownLite';
import { CodeBlock } from '../components/ui/CodeBlock';
import { Badge, ProgressBar } from '../components/ui/Primitives';
import { useToast } from '../components/ui/Toast';

const TEACHING_MODES = [
  { id: 'beginner', label: 'Learn' },
  { id: 'advanced', label: 'Deep Dive' },
  { id: 'practical', label: 'Practice' },
  { id: 'interview', label: 'Interview' },
  { id: 'revision', label: 'Revision' },
  { id: 'debug', label: 'Debug' },
];

export function AITutorPage({ onNavigate }) {
  const toast = useToast();
  const [meta, setMeta] = useState({ agents: [], ai_provider: {} });
  const [conversations, setConversations] = useState([]);
  const [convSearch, setConvSearch] = useState('');
  const [activeConv, setActiveConv] = useState(null);
  const [subjects, setSubjects] = useState([]);
  const [selectedSubjectId, setSelectedSubjectId] = useState('');
  const [recs, setRecs] = useState([]);
  const [attachedDoc, setAttachedDoc] = useState(null);

  const [mode, setMode] = useState('beginner');
  const [prompt, setPrompt] = useState('');
  const [sending, setSending] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [listening, setListening] = useState(false);
  const [showContext, setShowContext] = useState(true);
  const [copiedId, setCopiedId] = useState(null);
  const [expandedSources, setExpandedSources] = useState({});
  const [error, setError] = useState('');

  const endRef = useRef(null);
  const fileRef = useRef(null);

  const loadWorkspace = async () => {
    try {
      const [m, convs, subjs, recRes] = await Promise.all([
        api.chatMeta(),
        api.listConversations(),
        api.listSubjects(),
        api.recommendations(),
      ]);
      setMeta(m);
      setConversations(convs);
      setSubjects(subjs);
      setRecs(recRes.recommendations || []);
      if (subjs.length > 0 && !selectedSubjectId) setSelectedSubjectId(String(subjs[0].id));
      if (convs.length > 0 && !activeConv) {
        const detail = await api.getConversation(convs[0].id);
        setActiveConv(detail);
      }
    } catch (err) {
      setError(extractError(err));
    }
  };

  useEffect(() => { loadWorkspace(); }, []);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [activeConv?.messages?.length, sending]);

  const openConversation = async (id) => {
    try {
      const detail = await api.getConversation(id);
      setActiveConv(detail);
      const matchMode = TEACHING_MODES.find((tm) => tm.id === detail.level);
      if (matchMode) setMode(matchMode.id);
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const deleteConv = async (id, e) => {
    e.stopPropagation();
    try {
      await api.deleteConversation(id);
      setConversations((prev) => prev.filter((c) => c.id !== id));
      if (activeConv?.id === id) setActiveConv(null);
      toast.push('Conversation deleted.', 'info');
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const renameConv = async (conv, e) => {
    e.stopPropagation();
    const nextTitle = window.prompt('Rename conversation:', conv.title);
    if (!nextTitle || !nextTitle.trim()) return;
    try {
      const updated = await api.renameConversation(conv.id, nextTitle.trim());
      setConversations((prev) => prev.map((c) => (c.id === conv.id ? { ...c, title: updated.title } : c)));
      if (activeConv?.id === conv.id) setActiveConv((prev) => ({ ...prev, title: updated.title }));
      toast.push('Conversation renamed.', 'success');
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const handleAttachFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      if (selectedSubjectId) fd.append('subject_id', selectedSubjectId);
      const doc = await api.uploadDocument(fd);
      setAttachedDoc(doc);
      toast.push(`Attached "${doc.title}" (${doc.page_count}p indexed).`, 'success');
    } catch (err) {
      toast.push(extractError(err), 'error');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const sendMessage = async (textOverride) => {
    const text = (textOverride ?? prompt).trim();
    if (!text || sending) return;
    setPrompt('');
    setError('');
    setSending(true);
    try {
      const updated = await api.sendChat({
        conversation_id: activeConv?.id || null,
        subject_id: selectedSubjectId ? Number(selectedSubjectId) : null,
        document_id: attachedDoc?.id || null,
        prompt: text,
        level: mode,
      });
      setActiveConv(updated);
      setConversations(await api.listConversations());
      if (updated.latest_meta?.memories_saved?.length) {
        toast.push(`Memory saved: ${updated.latest_meta.memories_saved[0]}`, 'info');
      }
    } catch (err) {
      setError(extractError(err));
    } finally {
      setSending(false);
    }
  };

  const regenerateLast = () => {
    const msgs = activeConv?.messages || [];
    const lastUser = [...msgs].reverse().find((m) => m.sender === 'user');
    if (lastUser) sendMessage(lastUser.content);
  };

  const copyMessage = async (id, text) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 1500);
    } catch {
      toast.push('Could not copy message.', 'error');
    }
  };

  const speakMessage = (text) => {
    if (!('speechSynthesis' in window)) {
      toast.push('Text-to-speech not supported in this browser.', 'error');
      return;
    }
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(text.replace(/[#*`>]/g, '').slice(0, 900)));
  };

  const toggleVoice = () => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      toast.push('Voice input requires Chrome or Edge.', 'error');
      return;
    }
    if (listening) { setListening(false); return; }
    const rec = new SR();
    rec.lang = 'en-US';
    setListening(true);
    rec.onresult = (ev) => setPrompt((p) => (p ? `${p} ${ev.results[0][0].transcript}` : ev.results[0][0].transcript));
    rec.onerror = () => setListening(false);
    rec.onend = () => setListening(false);
    rec.start();
  };

  const filteredConvs = conversations.filter((c) => c.title.toLowerCase().includes(convSearch.toLowerCase()));
  const currentSubject = subjects.find((s) => String(s.id) === String(selectedSubjectId)) || subjects[0] || null;
  const subjTopics = currentSubject?.topics || [];
  const subjMastery = subjTopics.length ? Math.round(subjTopics.reduce((a, t) => a + (t.mastery_level || 0), 0) / subjTopics.length) : 0;
  const nextRec = recs.find((r) => currentSubject && r.subject === currentSubject.title) || recs[0] || null;
  const messages = activeConv?.messages || [];

  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: showContext ? '248px minmax(0, 1fr) 268px' : '248px minmax(0, 1fr)',
      height: 'calc(100vh - var(--topbar-h))',
      minHeight: 540,
      background: 'var(--bg-primary)',
    }}>
      {/* Left: Conversation History */}
      <aside style={{
        borderRight: '1px solid var(--border)',
        background: 'var(--bg-secondary)',
        display: 'flex', flexDirection: 'column', minHeight: 0,
      }}>
        <div style={{ padding: 10, borderBottom: '1px solid var(--border)', display: 'flex', flexDirection: 'column', gap: 8 }}>
          <button type="button" className="btn btn-secondary" style={{ width: '100%', justifyContent: 'flex-start' }} onClick={() => { setActiveConv(null); setError(''); }}>
            <Plus size={14} /> New conversation
          </button>
          <div style={{ position: 'relative' }}>
            <Search size={13} style={{ position: 'absolute', left: 9, top: 9, color: 'var(--text-tertiary)' }} />
            <input
              className="input"
              style={{ height: 30, paddingLeft: 28, fontSize: 12 }}
              value={convSearch}
              onChange={(e) => setConvSearch(e.target.value)}
              placeholder="Filter history..."
            />
          </div>
        </div>

        <div style={{ flex: 1, overflowY: 'auto', padding: 6 }}>
          {filteredConvs.length === 0 ? (
            <div style={{ padding: '20px 10px', textAlign: 'center', fontSize: 12, color: 'var(--text-tertiary)' }}>
              No conversations yet.
            </div>
          ) : filteredConvs.map((c) => {
            const active = activeConv?.id === c.id;
            return (
              <div
                key={c.id}
                onClick={() => openConversation(c.id)}
                style={{
                  display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6,
                  padding: '7px 8px', borderRadius: 'var(--r-md)', marginBottom: 2, cursor: 'pointer',
                  background: active ? 'var(--bg-surface)' : 'transparent',
                  border: active ? '1px solid var(--border)' : '1px solid transparent',
                }}
              >
                <div style={{ minWidth: 0 }}>
                  <div className="truncate" style={{ fontSize: 12.5, fontWeight: active ? 500 : 400, color: active ? 'var(--text-primary)' : 'var(--text-secondary)' }}>
                    {c.title}
                  </div>
                  <div style={{ fontSize: 11, color: 'var(--text-tertiary)' }}>{c.active_agent} · {c.level}</div>
                </div>
                <div className="row" style={{ gap: 2, flexShrink: 0 }}>
                  <button
                    type="button"
                    className="btn btn-ghost btn-icon btn-sm"
                    style={{ width: 22, height: 22 }}
                    onClick={(e) => renameConv(c, e)}
                    aria-label="Rename conversation"
                    title="Rename"
                  >
                    <Pencil size={11} />
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost btn-icon btn-sm"
                    style={{ width: 22, height: 22 }}
                    onClick={(e) => deleteConv(c.id, e)}
                    aria-label="Delete conversation"
                    title="Delete"
                  >
                    <Trash2 size={12} />
                  </button>
                </div>
              </div>
            );
          })}
        </div>

        <div style={{ padding: '10px 12px', borderTop: '1px solid var(--border)', fontSize: 11, color: 'var(--text-tertiary)' }}>
          Engine: <span style={{ color: 'var(--text-secondary)' }}>{meta.ai_provider?.provider || 'local_engine'}</span>
          {!meta.ai_provider?.llm_configured && ' (no API key set)'}
        </div>
      </aside>

      {/* Center: Distraction-free Chat */}
      <section style={{ display: 'flex', flexDirection: 'column', minWidth: 0, minHeight: 0 }}>
        {/* Header toolbar */}
        <div style={{
          height: 48, borderBottom: '1px solid var(--border)',
          padding: '0 16px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12,
          flexShrink: 0,
        }}>
          <div className="segmented" role="radiogroup" aria-label="Teaching mode">
            {TEACHING_MODES.map((tm) => (
              <button key={tm.id} type="button" className={mode === tm.id ? 'active' : ''} onClick={() => setMode(tm.id)}>
                {tm.label}
              </button>
            ))}
          </div>

          <button
            type="button"
            className="btn btn-ghost btn-icon btn-sm"
            onClick={() => setShowContext((v) => !v)}
            title={showContext ? 'Hide learning context' : 'Show learning context'}
          >
            {showContext ? <PanelRightClose size={15} /> : <PanelRightOpen size={15} />}
          </button>
        </div>

        {/* Thread */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '20px 24px' }}>
          <div style={{ maxWidth: 760, margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 20 }}>
            {error && <div className="banner banner-error">{error}</div>}

            {messages.length === 0 && (
              <div style={{ padding: '56px 12px', textAlign: 'center' }}>
                <h2 style={{ fontSize: 18, fontWeight: 600, letterSpacing: '-0.02em', marginBottom: 6 }}>
                  What would you like to work on?
                </h2>
                <p style={{ fontSize: 13, color: 'var(--text-secondary)', marginBottom: 20 }}>
                  Switch teaching modes above or attach notes to ground answers with page citations.
                </p>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, justifyContent: 'center' }}>
                  {[
                    'Explain dynamic programming with an example',
                    'My goal is to master SQL indexing and transactions',
                    'Review time complexity of nested loops',
                    'Show my mastery analytics and weak topics',
                  ].map((s) => (
                    <button key={s} type="button" className="btn btn-secondary btn-sm" onClick={() => sendMessage(s)}>
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m, idx) => {
              const isUser = m.sender === 'user';
              const isLastAssistant = !isUser && idx === messages.length - 1;
              return (
                <div key={m.id} style={{ borderBottom: isUser ? 'none' : '1px solid var(--border)', paddingBottom: isUser ? 0 : 18 }}>
                  {isUser ? (
                    <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                      <div style={{
                        maxWidth: '80%', padding: '9px 13px',
                        background: 'var(--bg-surface)', border: '1px solid var(--border)',
                        borderRadius: 'var(--r-lg)', fontSize: 13.5, color: 'var(--text-primary)',
                      }}>
                        {m.content}
                      </div>
                    </div>
                  ) : (
                    <div>
                      <div className="row-between" style={{ marginBottom: 8 }}>
                        <div className="row" style={{ gap: 6 }}>
                          <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-primary)' }}>LearnMate AI</span>
                          <Badge>{m.agent_used || 'tutor'}</Badge>
                          <Badge variant={m.confidence_level === 'verified_from_context' ? 'success' : m.confidence_level === 'uncertain_verify' ? 'warning' : 'default'}>
                            {m.confidence_level === 'verified_from_context' ? 'Cited' : m.confidence_level === 'uncertain_verify' ? 'Verify' : m.mode || 'learn'}
                          </Badge>
                        </div>
                        <div className="row" style={{ gap: 2 }}>
                          <button type="button" className="btn btn-ghost btn-icon btn-sm" style={{ width: 24, height: 24 }} onClick={() => copyMessage(m.id, m.content)} title="Copy response">
                            {copiedId === m.id ? <Check size={12} style={{ color: 'var(--success)' }} /> : <Copy size={12} />}
                          </button>
                          <button type="button" className="btn btn-ghost btn-icon btn-sm" style={{ width: 24, height: 24 }} onClick={() => speakMessage(m.content)} title="Read aloud">
                            <Volume2 size={12} />
                          </button>
                          {isLastAssistant && (
                            <button type="button" className="btn btn-ghost btn-icon btn-sm" style={{ width: 24, height: 24 }} onClick={regenerateLast} title="Regenerate response">
                              <RotateCcw size={12} />
                            </button>
                          )}
                        </div>
                      </div>

                      <MarkdownLite
                        text={
                          m.citations?.length > 0
                            ? String(m.content || '').replace(/\n*### From Your Library[\s\S]*?(?=\n\n> \*\*Saved to memory|\s*$)/i, '')
                            : m.content
                        }
                      />

                      {m.code_snippet && <CodeBlock code={m.code_snippet} language="snippet" />}

                      {m.citations?.length > 0 && (() => {
                        const isOpen = !!expandedSources[m.id];
                        return (
                          <div style={{ marginTop: 10 }}>
                            <button
                              type="button"
                              onClick={() => setExpandedSources((prev) => ({ ...prev, [m.id]: !prev[m.id] }))}
                              style={{
                                display: 'inline-flex', alignItems: 'center', gap: 6,
                                padding: '4px 9px', borderRadius: 'var(--r-sm)',
                                background: 'var(--bg-inset)', border: '1px solid var(--border)',
                                color: 'var(--text-secondary)', fontSize: 12, cursor: 'pointer',
                              }}
                            >
                              <BookOpen size={12} style={{ color: 'var(--text-tertiary)' }} />
                              <span>{m.citations.length} {m.citations.length === 1 ? 'source' : 'sources'} from library</span>
                              {isOpen ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
                            </button>

                            {isOpen && (
                              <div style={{
                                marginTop: 8,
                                border: '1px solid var(--border)',
                                borderRadius: 'var(--r-md)',
                                background: 'var(--bg-inset)',
                                overflow: 'hidden',
                              }}>
                                {m.citations.map((c, ci) => {
                                  const matchPct = Math.min(100, Math.round((c.relevance_score || 0) * 100));
                                  return (
                                    <div
                                      key={ci}
                                      style={{
                                        padding: '9px 12px',
                                        borderBottom: ci < m.citations.length - 1 ? '1px solid var(--border)' : 'none',
                                      }}
                                    >
                                      <div className="row-between" style={{ marginBottom: 4, gap: 8 }}>
                                        <span style={{ fontSize: 12, fontWeight: 500, color: 'var(--text-primary)' }}>
                                          {c.document_title}
                                          <span style={{ color: 'var(--text-tertiary)', fontWeight: 400 }}> · p. {c.page_number}</span>
                                        </span>
                                        <span className="tabular" style={{ fontSize: 11, color: 'var(--text-tertiary)' }}>
                                          {matchPct}% match
                                        </span>
                                      </div>
                                      <div style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                                        {c.excerpt}
                                      </div>
                                    </div>
                                  );
                                })}
                                <div style={{ padding: '6px 12px', borderTop: '1px solid var(--border)', display: 'flex', justifyContent: 'flex-end' }}>
                                  <button type="button" className="btn btn-ghost btn-sm" style={{ height: 24, fontSize: 11.5 }} onClick={() => onNavigate('library')}>
                                    Open Knowledge Library
                                  </button>
                                </div>
                              </div>
                            )}
                          </div>
                        );
                      })()}

                      {m.practice_question && (
                        <div style={{ marginTop: 10, padding: '8px 12px', background: 'var(--bg-inset)', border: '1px solid var(--border)', borderRadius: 'var(--r-md)', fontSize: 12.5, color: 'var(--text-secondary)' }}>
                          <strong style={{ color: 'var(--text-primary)' }}>Check understanding:</strong> {m.practice_question}
                        </div>
                      )}

                      {m.follow_ups?.length > 0 && (
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 10 }}>
                          {m.follow_ups.map((f, fi) => (
                            <button key={fi} type="button" className="btn btn-secondary btn-sm" style={{ fontSize: 12 }} onClick={() => sendMessage(f)}>
                              {f}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}

            {sending && (
              <div style={{ fontSize: 12.5, color: 'var(--text-tertiary)' }}>Thinking...</div>
            )}
            <div ref={endRef} />
          </div>
        </div>

        {/* Composer */}
        <div style={{ borderTop: '1px solid var(--border)', padding: '12px 24px 14px', background: 'var(--bg-primary)', flexShrink: 0 }}>
          <div style={{ maxWidth: 760, margin: '0 auto' }}>
            {attachedDoc && (
              <div style={{ marginBottom: 8, display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12, padding: '3px 8px', background: 'var(--bg-surface)', border: '1px solid var(--border)', borderRadius: 'var(--r-sm)' }}>
                <Paperclip size={12} /> {attachedDoc.title} ({attachedDoc.page_count}p)
                <button type="button" onClick={() => setAttachedDoc(null)} style={{ background: 'none', border: 'none', color: 'var(--text-tertiary)', cursor: 'pointer', display: 'flex' }}><X size={12} /></button>
              </div>
            )}
            <form
              onSubmit={(e) => { e.preventDefault(); sendMessage(); }}
              style={{
                display: 'flex', alignItems: 'center', gap: 6,
                background: 'var(--bg-secondary)', border: '1px solid var(--border)',
                borderRadius: 'var(--r-lg)', padding: '6px 8px',
              }}
            >
              <input ref={fileRef} type="file" hidden accept=".pdf,.docx,.pptx,.txt,.md" onChange={handleAttachFile} />
              <button type="button" className="btn btn-ghost btn-icon btn-sm" onClick={() => fileRef.current?.click()} disabled={uploading} title="Attach document for RAG">
                <Paperclip size={15} />
              </button>
              <button type="button" className="btn btn-ghost btn-icon btn-sm" onClick={toggleVoice} title="Voice input" style={{ color: listening ? 'var(--error)' : undefined }}>
                {listening ? <MicOff size={15} /> : <Mic size={15} />}
              </button>
              <input
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder={`Ask a question (${TEACHING_MODES.find((t) => t.id === mode)?.label} mode)...`}
                style={{ flex: 1, background: 'transparent', border: 'none', outline: 'none', fontSize: 13.5, color: 'var(--text-primary)', padding: '4px 6px' }}
              />
              <button type="submit" className="btn btn-primary btn-sm" disabled={sending || !prompt.trim()}>
                <Send size={13} /> Send
              </button>
            </form>
          </div>
        </div>
      </section>

      {/* Right: Contextual Learning Panel */}
      {showContext && (
        <aside style={{
          borderLeft: '1px solid var(--border)',
          background: 'var(--bg-secondary)',
          padding: 14,
          overflowY: 'auto',
          display: 'flex', flexDirection: 'column', gap: 16,
        }}>
          <div>
            <label className="field-label">Current subject</label>
            <select className="select" value={selectedSubjectId} onChange={(e) => setSelectedSubjectId(e.target.value)}>
              {subjects.map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
            </select>
          </div>

          <div style={{ paddingTop: 12, borderTop: '1px solid var(--border)' }}>
            <div className="row-between" style={{ fontSize: 12, marginBottom: 6 }}>
              <span style={{ color: 'var(--text-secondary)' }}>Subject progress</span>
              <span className="tabular" style={{ fontWeight: 600 }}>{subjMastery}%</span>
            </div>
            <ProgressBar value={subjMastery} tone={subjMastery >= 75 ? 'success' : 'accent'} />
          </div>

          <div style={{ paddingTop: 12, borderTop: '1px solid var(--border)' }}>
            <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-tertiary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 8 }}>
              Related concepts
            </div>
            {subjTopics.length === 0 ? (
              <div style={{ fontSize: 12, color: 'var(--text-tertiary)' }}>No topics in this subject yet.</div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                {subjTopics.slice(0, 6).map((t) => (
                  <button
                    key={t.id}
                    type="button"
                    className="sidebar-link"
                    style={{ padding: '5px 8px', justifyContent: 'space-between', fontSize: 12 }}
                    onClick={() => sendMessage(`Explain ${t.title}`)}
                  >
                    <span className="truncate">{t.title}</span>
                    <span className="tabular" style={{ fontSize: 11, color: t.is_weak ? 'var(--warning)' : 'var(--text-tertiary)' }}>{Math.round(t.mastery_level || 0)}%</span>
                  </button>
                ))}
              </div>
            )}
          </div>

          {nextRec && (
            <div style={{ paddingTop: 12, borderTop: '1px solid var(--border)' }}>
              <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-tertiary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 6 }}>
                Suggested next topic
              </div>
              <div style={{ padding: 10, background: 'var(--bg-surface)', border: '1px solid var(--border)', borderRadius: 'var(--r-md)' }}>
                <div style={{ fontSize: 12.5, fontWeight: 500, color: 'var(--text-primary)', marginBottom: 3 }}>{nextRec.topic_title}</div>
                <div style={{ fontSize: 11.5, color: 'var(--text-secondary)', marginBottom: 8 }}>{nextRec.recommended_action}</div>
                <button type="button" className="btn btn-secondary btn-sm" style={{ width: '100%' }} onClick={() => sendMessage(`Teach me ${nextRec.topic_title} step by step`)}>
                  Start studying
                </button>
              </div>
            </div>
          )}

          <div style={{ marginTop: 'auto', paddingTop: 12, borderTop: '1px solid var(--border)' }}>
            <button type="button" className="btn btn-ghost btn-sm" style={{ width: '100%', justifyContent: 'flex-start' }} onClick={() => onNavigate('library')}>
              <BookOpen size={13} /> Manage Knowledge Library
            </button>
          </div>
        </aside>
      )}
    </div>
  );
}
