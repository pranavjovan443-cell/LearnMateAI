import React, { useState, useEffect } from 'react';
import { Search, X, FileText, MessageSquare, HelpCircle, Layers, Bookmark, ArrowRight } from 'lucide-react';
import { api } from '../services/api';

export function GlobalSearchModal({ isOpen, onClose, onNavigate }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!query.trim()) {
      setResults(null);
      return;
    }
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await api.globalSearch(query);
        setResults(res);
      } catch (err) {
        console.error("Search error", err);
      } finally {
        setLoading(false);
      }
    }, 250);

    return () => clearTimeout(timer);
  }, [query]);

  if (!isOpen) return null;

  const handleSelectResult = (tabName) => {
    if (onNavigate) onNavigate(tabName);
    onClose();
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="card-panel"
        onClick={(e) => e.stopPropagation()}
        style={{ width: '600px', maxWidth: '92vw', maxHeight: '80vh', display: 'flex', flexDirection: 'column', padding: '20px' }}
      >
        {/* Search Header Input */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', paddingBottom: '14px', borderBottom: '1px solid var(--border-subtle)' }}>
          <Search size={20} color="var(--primary)" />
          <input
            type="text"
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search notes, documents, quizzes, flashcards, AI doubts..."
            style={{ flex: 1, background: 'transparent', border: 'none', outline: 'none', fontSize: '1rem', color: 'var(--text-primary)' }}
          />
          <button onClick={onClose} style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}>
            <X size={20} />
          </button>
        </div>

        {/* Search Content Results */}
        <div style={{ flex: 1, overflowY: 'auto', paddingTop: '16px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {loading && <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Searching across workspace...</div>}

          {!loading && !query && (
            <div style={{ textAlign: 'center', padding: '30px 0', color: 'var(--text-muted)', fontSize: '0.88rem' }}>
              Type anything to search documents, study cards, quizzes, and saved notes.
            </div>
          )}

          {!loading && results && (
            <>
              {/* Documents Results */}
              {results.documents?.length > 0 && (
                <div>
                  <div style={{ fontSize: '0.75rem', fontWeight: 800, textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <FileText size={14} /> Documents & Study Materials
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {results.documents.map(d => (
                      <div
                        key={d.id}
                        onClick={() => handleSelectResult('documents')}
                        style={{ padding: '10px 14px', borderRadius: 'var(--radius-sm)', background: 'var(--bg-input)', cursor: 'pointer', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
                      >
                        <div>
                          <div style={{ fontWeight: 700, fontSize: '0.88rem', color: 'var(--text-primary)' }}>{d.title}</div>
                          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{d.summary}</div>
                        </div>
                        <ArrowRight size={16} color="var(--primary)" />
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Flashcard Results */}
              {results.flashcards?.length > 0 && (
                <div>
                  <div style={{ fontSize: '0.75rem', fontWeight: 800, textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <Layers size={14} /> Flashcards
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {results.flashcards.map(fc => (
                      <div
                        key={fc.id}
                        onClick={() => handleSelectResult('flashcards')}
                        style={{ padding: '10px 14px', borderRadius: 'var(--radius-sm)', background: 'var(--bg-input)', cursor: 'pointer', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
                      >
                        <div>
                          <div style={{ fontWeight: 700, fontSize: '0.88rem', color: 'var(--text-primary)' }}>{fc.front}</div>
                          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{fc.back}</div>
                        </div>
                        <ArrowRight size={16} color="var(--primary)" />
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Quizzes Results */}
              {results.quizzes?.length > 0 && (
                <div>
                  <div style={{ fontSize: '0.75rem', fontWeight: 800, textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <HelpCircle size={14} /> Quizzes
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {results.quizzes.map(q => (
                      <div
                        key={q.id}
                        onClick={() => handleSelectResult('quizzes')}
                        style={{ padding: '10px 14px', borderRadius: 'var(--radius-sm)', background: 'var(--bg-input)', cursor: 'pointer', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
                      >
                        <div>
                          <div style={{ fontWeight: 700, fontSize: '0.88rem', color: 'var(--text-primary)' }}>{q.title}</div>
                          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>Difficulty: {q.difficulty}</div>
                        </div>
                        <ArrowRight size={16} color="var(--primary)" />
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Bookmarks Results */}
              {results.bookmarks?.length > 0 && (
                <div>
                  <div style={{ fontSize: '0.75rem', fontWeight: 800, textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <Bookmark size={14} /> Saved Bookmarks
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {results.bookmarks.map(b => (
                      <div
                        key={b.id}
                        onClick={() => handleSelectResult('bookmarks')}
                        style={{ padding: '10px 14px', borderRadius: 'var(--radius-sm)', background: 'var(--bg-input)', cursor: 'pointer', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
                      >
                        <div>
                          <div style={{ fontWeight: 700, fontSize: '0.88rem', color: 'var(--text-primary)' }}>{b.title}</div>
                          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{b.content}</div>
                        </div>
                        <ArrowRight size={16} color="var(--primary)" />
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
