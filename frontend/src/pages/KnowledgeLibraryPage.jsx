import React, { useEffect, useMemo, useState } from 'react';
import { Upload, FileText, Trash2, Search, Headphones, Layers, Bookmark, MessageSquare, Plus } from 'lucide-react';
import { api, extractError } from '../services/api';
import { MarkdownLite } from '../components/MarkdownLite';
import { Badge, EmptyState, ErrorBanner, PageHeader, Panel, SkeletonRows, Tabs } from '../components/ui/Primitives';
import { useToast } from '../components/ui/Toast';

export function KnowledgeLibraryPage({ onNavigate }) {
  const toast = useToast();
  const [tab, setTab] = useState('documents'); // documents | bookmarks | conversations | flashcards
  const [docs, setDocs] = useState([]);
  const [bookmarks, setBookmarks] = useState([]);
  const [convs, setConvs] = useState([]);
  const [cards, setCards] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [docSubTab, setDocSubTab] = useState('short'); // short | detailed | exam | podcast
  const [query, setQuery] = useState('');
  const [sortBy, setSortBy] = useState('newest'); // newest | name
  const [ragQ, setRagQ] = useState('');
  const [ragAns, setRagAns] = useState(null);
  const [bmForm, setBmForm] = useState({ title: '', category: 'Note', content: '' });
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [d, b, c, f] = await Promise.all([
        api.listDocuments(),
        api.listBookmarks(),
        api.listConversations(),
        api.listFlashcards(false),
      ]);
      setDocs(d);
      setBookmarks(b);
      setConvs(c);
      setCards(f);
      if (d.length > 0 && !selectedDoc) setSelectedDoc(d[0]);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      const doc = await api.uploadDocument(fd);
      toast.push(`Indexed "${doc.title}" (${doc.page_count} page(s), ${doc.chunks_count} chunks).`, 'success');
      await load();
      setSelectedDoc(doc);
      setTab('documents');
    } catch (err) {
      toast.push(extractError(err), 'error');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleDeleteDoc = async (id) => {
    try {
      await api.deleteDocument(id);
      const next = docs.filter((d) => d.id !== id);
      setDocs(next);
      if (selectedDoc?.id === id) setSelectedDoc(next[0] || null);
      setRagAns(null);
      toast.push('Document deleted.', 'info');
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const handleAsk = async (e) => {
    e.preventDefault();
    if (!selectedDoc || !ragQ.trim()) return;
    setAsking(true);
    try {
      setRagAns(await api.askDocument(selectedDoc.id, ragQ.trim()));
    } catch (err) {
      toast.push(extractError(err), 'error');
    } finally {
      setAsking(false);
    }
  };

  const handleAddBookmark = async (e) => {
    e.preventDefault();
    if (!bmForm.title.trim() || !bmForm.content.trim()) return;
    try {
      await api.addBookmark(bmForm);
      setBmForm({ title: '', category: 'Note', content: '' });
      setBookmarks(await api.listBookmarks());
      toast.push('Bookmark saved.', 'success');
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const generateCardsFromDoc = async () => {
    if (!selectedDoc) return;
    try {
      await api.generateFlashcards({ document_id: selectedDoc.id, topic: selectedDoc.title, count: 5 });
      setCards(await api.listFlashcards(false));
      toast.push('Generated 5 flashcards from document.', 'success');
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const speakPodcast = () => {
    if (!selectedDoc?.podcast_script || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(selectedDoc.podcast_script));
    toast.push('Playing podcast explanation.', 'info');
  };

  const filteredDocs = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = docs.filter((d) => !q || d.title.toLowerCase().includes(q) || (d.file_type || '').toLowerCase().includes(q));
    return sortBy === 'name'
      ? [...list].sort((a, b) => a.title.localeCompare(b.title))
      : [...list].sort((a, b) => new Date(b.created_at || 0) - new Date(a.created_at || 0));
  }, [docs, query, sortBy]);

  const filteredBookmarks = bookmarks.filter((b) => !query || b.title.toLowerCase().includes(query.toLowerCase()) || b.content.toLowerCase().includes(query.toLowerCase()));
  const filteredConvs = convs.filter((c) => !query || c.title.toLowerCase().includes(query.toLowerCase()));
  const filteredCards = cards.filter((c) => !query || c.front.toLowerCase().includes(query.toLowerCase()) || c.topic_name.toLowerCase().includes(query.toLowerCase()));

  return (
    <div>
      <PageHeader
        title="Knowledge Library"
        subtitle="Documents, saved conversations, bookmarks, and study notes in one searchable archive."
        actions={
          <label className="btn btn-primary" style={{ cursor: 'pointer' }}>
            <Upload size={14} /> {uploading ? 'Indexing...' : 'Upload document'}
            <input type="file" hidden accept=".pdf,.docx,.pptx,.txt,.md" onChange={handleUpload} disabled={uploading} />
          </label>
        }
      />

      <ErrorBanner message={error} onRetry={load} />

      {/* Filter bar */}
      <div className="row-between" style={{ marginBottom: 14, flexWrap: 'wrap', gap: 10 }}>
        <Tabs
          value={tab}
          onChange={setTab}
          items={[
            { id: 'documents', label: 'Documents', icon: FileText, count: docs.length },
            { id: 'bookmarks', label: 'Bookmarks & Notes', icon: Bookmark, count: bookmarks.length },
            { id: 'conversations', label: 'Saved Conversations', icon: MessageSquare, count: convs.length },
            { id: 'flashcards', label: 'Flashcards', icon: Layers, count: cards.length },
          ]}
        />
        <div className="row" style={{ gap: 8 }}>
          <div style={{ position: 'relative' }}>
            <Search size={13} style={{ position: 'absolute', left: 9, top: 9, color: 'var(--text-tertiary)' }} />
            <input className="input" style={{ width: 220, height: 32, paddingLeft: 28 }} value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search library..." />
          </div>
          {tab === 'documents' && (
            <select className="select" style={{ width: 120, height: 32 }} value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
              <option value="newest">Newest</option>
              <option value="name">Name</option>
            </select>
          )}
        </div>
      </div>

      {loading ? (
        <div className="panel"><SkeletonRows rows={5} /></div>
      ) : (
        <>
          {tab === 'documents' && (
            <div style={{ display: 'grid', gridTemplateColumns: '300px minmax(0, 1fr)', gap: 16 }}>
              <Panel title="Files" meta={`${filteredDocs.length}`}>
                {filteredDocs.length === 0 ? (
                  <EmptyState icon={FileText} title="No documents" description="Upload a PDF, DOCX, PPTX, or TXT file." />
                ) : (
                  <div style={{ maxHeight: 540, overflowY: 'auto' }}>
                    {filteredDocs.map((d) => {
                      const active = selectedDoc?.id === d.id;
                      return (
                        <div
                          key={d.id}
                          className="surface-row"
                          onClick={() => { setSelectedDoc(d); setRagAns(null); }}
                          style={{ cursor: 'pointer', background: active ? 'var(--bg-surface)' : undefined }}
                        >
                          <div style={{ minWidth: 0, flex: 1 }}>
                            <div className="truncate" style={{ fontSize: 13, fontWeight: active ? 600 : 500, color: 'var(--text-primary)' }}>{d.title}</div>
                            <div style={{ fontSize: 11.5, color: 'var(--text-tertiary)' }}>
                              {d.file_type.toUpperCase()} · {d.page_count}p · {d.chunks_count} chunks
                            </div>
                          </div>
                          <button type="button" className="btn btn-ghost btn-icon btn-sm" style={{ width: 24, height: 24 }} onClick={(e) => { e.stopPropagation(); handleDeleteDoc(d.id); }}>
                            <Trash2 size={12} />
                          </button>
                        </div>
                      );
                    })}
                  </div>
                )}
              </Panel>

              <div className="stack">
                {!selectedDoc ? (
                  <Panel><EmptyState icon={FileText} title="Select a document" description="Choose a file on the left to inspect summaries and run page-cited queries." /></Panel>
                ) : (
                  <>
                    <Panel
                      title={selectedDoc.title}
                      meta={`${selectedDoc.word_count} words · ${selectedDoc.page_count} page(s)`}
                      actions={
                        <>
                          <button type="button" className="btn btn-secondary btn-sm" onClick={generateCardsFromDoc}><Layers size={12} /> Flashcards</button>
                          <button type="button" className="btn btn-secondary btn-sm" onClick={speakPodcast}><Headphones size={12} /> Listen</button>
                        </>
                      }
                    >
                      <div style={{ padding: '0 16px' }}>
                        <Tabs
                          value={docSubTab}
                          onChange={setDocSubTab}
                          items={[
                            { id: 'short', label: 'Overview' },
                            { id: 'detailed', label: 'Chapters' },
                            { id: 'exam', label: 'Exam Sheet' },
                            { id: 'podcast', label: 'Audio Script' },
                          ]}
                        />
                      </div>
                      <div style={{ padding: 16 }}>
                        {docSubTab === 'short' && <MarkdownLite text={selectedDoc.summary_short} />}
                        {docSubTab === 'detailed' && <MarkdownLite text={selectedDoc.summary_detailed} />}
                        {docSubTab === 'exam' && <MarkdownLite text={selectedDoc.summary_exam} />}
                        {docSubTab === 'podcast' && (
                          <pre style={{ margin: 0, whiteSpace: 'pre-wrap', fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.65 }}>
                            {selectedDoc.podcast_script}
                          </pre>
                        )}
                      </div>
                    </Panel>

                    <Panel title="Ask this document" meta="Hybrid vector retrieval with page citations" padded>
                      <form onSubmit={handleAsk} style={{ display: 'flex', gap: 8, marginBottom: ragAns ? 14 : 0 }}>
                        <input className="input" value={ragQ} onChange={(e) => setRagQ(e.target.value)} placeholder="Ask a question grounded in this document..." />
                        <button type="submit" className="btn btn-primary" disabled={asking || !ragQ.trim()}>{asking ? 'Searching...' : 'Ask'}</button>
                      </form>
                      {ragAns && (
                        <div>
                          <div className="row" style={{ gap: 6, flexWrap: 'wrap', marginBottom: 10 }}>
                            {(ragAns.citations || []).map((c, i) => (
                              <Badge key={i} variant="success">Page {c.page_number} · score {c.relevance_score}</Badge>
                            ))}
                          </div>
                          <MarkdownLite text={ragAns.answer} />
                        </div>
                      )}
                    </Panel>
                  </>
                )}
              </div>
            </div>
          )}

          {tab === 'bookmarks' && (
            <div className="stack">
              <Panel title="Save note or bookmark" padded>
                <form onSubmit={handleAddBookmark} style={{ display: 'grid', gridTemplateColumns: '1fr 140px 2fr auto', gap: 8, alignItems: 'end' }}>
                  <div><label className="field-label">Title</label><input className="input" required value={bmForm.title} onChange={(e) => setBmForm({ ...bmForm, title: e.target.value })} /></div>
                  <div>
                    <label className="field-label">Category</label>
                    <select className="select" value={bmForm.category} onChange={(e) => setBmForm({ ...bmForm, category: e.target.value })}>
                      <option>Note</option><option>AI Response</option><option>Resource</option><option>Question</option>
                    </select>
                  </div>
                  <div><label className="field-label">Content</label><input className="input" required value={bmForm.content} onChange={(e) => setBmForm({ ...bmForm, content: e.target.value })} /></div>
                  <button type="submit" className="btn btn-primary"><Plus size={14} /> Save</button>
                </form>
              </Panel>
              <Panel title="Saved items" meta={`${filteredBookmarks.length}`}>
                {filteredBookmarks.length === 0 ? (
                  <EmptyState icon={Bookmark} title="No bookmarks yet" description="Save key notes, explanations, and references above." />
                ) : (
                  <table className="data-table">
                    <thead><tr><th>Title</th><th>Category</th><th>Content</th></tr></thead>
                    <tbody>
                      {filteredBookmarks.map((b) => (
                        <tr key={b.id}>
                          <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{b.title}</td>
                          <td><Badge>{b.category}</Badge></td>
                          <td>{b.content}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </Panel>
            </div>
          )}

          {tab === 'conversations' && (
            <Panel title="Saved Tutor Conversations" meta={`${filteredConvs.length}`}>
              {filteredConvs.length === 0 ? (
                <EmptyState icon={MessageSquare} title="No conversations saved" description="Start a session in AI Tutor to build your study archive." />
              ) : (
                <table className="data-table">
                  <thead><tr><th>Title</th><th>Agent</th><th>Mode</th><th>Action</th></tr></thead>
                  <tbody>
                    {filteredConvs.map((c) => (
                      <tr key={c.id}>
                        <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{c.title}</td>
                        <td><Badge>{c.active_agent || 'tutor'}</Badge></td>
                        <td>{c.level}</td>
                        <td><button type="button" className="btn btn-secondary btn-sm" onClick={() => onNavigate('tutor')}>Open</button></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </Panel>
          )}

          {tab === 'flashcards' && (
            <Panel
              title="Flashcards"
              meta={`${filteredCards.length}`}
              actions={<button type="button" className="btn btn-secondary btn-sm" onClick={() => onNavigate('flashcards')}>Open review studio</button>}
            >
              {filteredCards.length === 0 ? (
                <EmptyState icon={Layers} title="No flashcards yet" description="Generate cards from a document or inside the Flashcards page." />
              ) : (
                <table className="data-table">
                  <thead><tr><th>Prompt</th><th>Topic</th><th>Interval</th></tr></thead>
                  <tbody>
                    {filteredCards.map((c) => (
                      <tr key={c.id}>
                        <td style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{c.front}</td>
                        <td><Badge>{c.topic_name}</Badge></td>
                        <td className="tabular">{c.interval_days || 0}d (EF {c.ease_factor || 2.5})</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </Panel>
          )}
        </>
      )}
    </div>
  );
}
