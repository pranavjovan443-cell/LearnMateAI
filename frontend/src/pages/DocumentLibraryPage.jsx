import React, { useEffect, useState } from 'react';
import { Upload, FileText, Trash2, Search, Headphones, Layers, Sparkles, BookOpen } from 'lucide-react';
import { api, extractError } from '../services/api';
import { MarkdownLite } from '../components/MarkdownLite';

export function DocumentLibraryPage({ onNavigate }) {
  const [docs, setDocs] = useState([]);
  const [selected, setSelected] = useState(null);
  const [summaryTab, setSummaryTab] = useState('short'); // short | detailed | exam | podcast
  const [question, setQuestion] = useState('');
  const [ragAnswer, setRagAnswer] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [asking, setAsking] = useState(false);
  const [info, setInfo] = useState('');
  const [error, setError] = useState('');

  const load = async () => {
    try {
      const list = await api.listDocuments();
      setDocs(list);
      if (list.length > 0 && !selected) setSelected(list[0]);
    } catch (err) {
      setError(extractError(err));
    }
  };

  useEffect(() => { load(); }, []);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true); setError(''); setInfo('');
    try {
      const fd = new FormData();
      fd.append('file', file);
      const doc = await api.uploadDocument(fd);
      setInfo(`Indexed "${doc.title}" (${doc.page_count} page(s), ${doc.chunks_count} embedded vector chunks).`);
      await load();
      setSelected(doc);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleAsk = async (e) => {
    e.preventDefault();
    if (!selected || !question.trim()) return;
    setAsking(true); setError('');
    try {
      const res = await api.askDocument(selected.id, question);
      setRagAnswer(res);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setAsking(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteDocument(id);
      const next = docs.filter((d) => d.id !== id);
      setDocs(next);
      setSelected(next[0] || null);
      setRagAnswer(null);
    } catch (err) {
      setError(extractError(err));
    }
  };

  const handleGenFlashcards = async () => {
    if (!selected) return;
    try {
      await api.generateFlashcards({ document_id: selected.id, topic: selected.title, count: 5 });
      setInfo('Generated 5 SM-2 flashcards grounded in this document! View them in Analytics → Flashcards.');
    } catch (err) {
      setError(extractError(err));
    }
  };

  const playPodcast = () => {
    if (!selected?.podcast_script || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utt = new SpeechSynthesisUtterance(selected.podcast_script);
    utt.rate = 1.0;
    window.speechSynthesis.speak(utt);
    setInfo('Playing audio podcast explanation using browser Text-to-Speech.');
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }} className="animate-in">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h1 style={{ fontSize: '1.6rem', fontWeight: 800 }}>Document Intelligence Library</h1>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.86rem' }}>Upload PDF, DOCX, PPTX, or TXT/MD for dense vector RAG, page citations, exam sheets, flashcards & podcasts.</p>
        </div>
        <label className="btn-brand" style={{ cursor: 'pointer' }}>
          <Upload size={15} /> {uploading ? 'Indexing...' : 'Upload Document'}
          <input type="file" accept=".pdf,.docx,.pptx,.txt,.md" onChange={handleUpload} hidden disabled={uploading} />
        </label>
      </div>

      {error && <div className="alert-error">{error}</div>}
      {info && <div className="alert-success">{info}</div>}

      <div style={{ display: 'grid', gridTemplateColumns: '290px 1fr', gap: 16 }}>
        {/* Document list */}
        <aside className="glass-card" style={{ padding: 14, display: 'flex', flexDirection: 'column', gap: 8 }}>
          <h3 style={{ fontSize: '0.9rem', fontWeight: 700 }}>Indexed Library ({docs.length})</h3>
          {docs.length === 0 ? (
            <div className="empty-state" style={{ padding: 18, fontSize: '0.8rem' }}>No documents uploaded yet. Upload a PDF, DOCX, PPTX, or TXT file to start!</div>
          ) : docs.map((d) => (
            <div
              key={d.id}
              onClick={() => { setSelected(d); setRagAnswer(null); }}
              style={{
                padding: '10px 11px', borderRadius: 10, cursor: 'pointer',
                background: selected?.id === d.id ? 'rgba(99,102,241,0.2)' : 'var(--bg-input)',
                border: selected?.id === d.id ? '1px solid var(--border-accent)' : '1px solid var(--border)',
                display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8,
              }}
            >
              <div style={{ minWidth: 0 }}>
                <div style={{ fontSize: '0.82rem', fontWeight: 600, color: '#fff', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  <FileText size={13} style={{ verticalAlign: 'middle', marginRight: 5 }} />{d.title}
                </div>
                <div style={{ fontSize: '0.7rem', color: 'var(--text-subtle)' }}>{d.file_type.toUpperCase()} · {d.page_count}p · {d.chunks_count} chunks</div>
              </div>
              <button onClick={(e) => { e.stopPropagation(); handleDelete(d.id); }} style={{ background: 'none', border: 'none', color: '#94A3B8', cursor: 'pointer' }}><Trash2 size={13} /></button>
            </div>
          ))}
        </aside>

        {/* Document Detail & RAG */}
        <section style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {!selected ? (
            <div className="glass-card empty-state">Select or upload a document to inspect grounded summaries and ask page-cited questions.</div>
          ) : (
            <>
              <div className="glass-card">
                <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10, marginBottom: 14 }}>
                  <div>
                    <h2 style={{ fontSize: '1.2rem', fontWeight: 700 }}>{selected.title}</h2>
                    <div style={{ display: 'flex', gap: 6, marginTop: 6 }}>
                      <span className="pill pill-purple">{selected.file_type.toUpperCase()}</span>
                      <span className="pill pill-blue">{selected.page_count} page(s)</span>
                      <span className="pill pill-green">{selected.word_count} words · {selected.chunks_count} vectors</span>
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                    <button className="btn-ghost" onClick={handleGenFlashcards}><Layers size={14} /> Flashcards</button>
                    <button className="btn-ghost" onClick={playPodcast}><Headphones size={14} /> Play Podcast</button>
                    <button className="btn-ghost" onClick={() => onNavigate('quizzes')}><Sparkles size={14} /> Quiz</button>
                  </div>
                </div>

                <div style={{ display: 'flex', gap: 6, marginBottom: 14, flexWrap: 'wrap' }}>
                  {[['short', 'Overview'], ['detailed', 'Chapter Breakdown'], ['exam', 'Exam Cheat Sheet'], ['podcast', 'Podcast Script']].map(([id, label]) => (
                    <button key={id} className={summaryTab === id ? 'btn-brand' : 'btn-ghost'} style={{ padding: '6px 12px', fontSize: '0.78rem' }} onClick={() => setSummaryTab(id)}>
                      {label}
                    </button>
                  ))}
                </div>

                <div style={{ padding: 14, borderRadius: 12, background: 'var(--bg-input)', border: '1px solid var(--border)' }}>
                  {summaryTab === 'short' && <MarkdownLite text={selected.summary_short} />}
                  {summaryTab === 'detailed' && <MarkdownLite text={selected.summary_detailed} />}
                  {summaryTab === 'exam' && <MarkdownLite text={selected.summary_exam} />}
                  {summaryTab === 'podcast' && (
                    <div>
                      <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 8 }}>
                        <button className="btn-brand" style={{ padding: '6px 12px', fontSize: '0.76rem' }} onClick={playPodcast}><Headphones size={13} /> Speak Audio</button>
                      </div>
                      <pre className="code-surface" style={{ fontFamily: 'var(--font-sans)', lineHeight: 1.7 }}>{selected.podcast_script}</pre>
                    </div>
                  )}
                </div>

                {selected.key_points?.length > 0 && (
                  <div style={{ marginTop: 14 }}>
                    <div className="lm-label">Extracted Key Points</div>
                    <div style={{ display: 'grid', gap: 6 }}>
                      {selected.key_points.map((kp, i) => (
                        <div key={i} style={{ fontSize: '0.83rem', color: '#CBD5E1', padding: '7px 10px', borderRadius: 8, background: 'rgba(99,102,241,0.06)' }}>• {kp}</div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Vector RAG Q&A */}
              <div className="glass-card">
                <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: 10, display: 'flex', alignItems: 'center', gap: 7 }}>
                  <Search size={15} color="#60A5FA" /> Ask This Document (Hybrid Vector RAG with Citations)
                </h3>
                <form onSubmit={handleAsk} style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
                  <input className="lm-input" value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask anything grounded in this uploaded file..." />
                  <button className="btn-brand" type="submit" disabled={asking || !question.trim()}>{asking ? 'Searching...' : 'Ask'}</button>
                </form>

                {ragAnswer && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                      {(ragAnswer.citations || []).map((c, idx) => (
                        <span key={idx} className="pill pill-green"><BookOpen size={11} /> Page {c.page_number} · score {c.relevance_score}</span>
                      ))}
                    </div>
                    <div style={{ padding: 14, borderRadius: 12, background: 'var(--bg-input)', border: '1px solid var(--border)' }}>
                      <MarkdownLite text={ragAnswer.answer} />
                    </div>
                  </div>
                )}
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  );
}
