import React, { useState, useEffect } from 'react';
import { Bookmark, Trash2, Tag, BookOpen, Layers, Sparkles } from 'lucide-react';
import { api } from '../services/api';

export function BookmarksManager() {
  const [activeCategory, setActiveCategory] = useState('All');
  const [bookmarks, setBookmarks] = useState([]);

  useEffect(() => {
    loadBookmarks();
  }, []);

  const loadBookmarks = async () => {
    const data = await api.getBookmarks();
    setBookmarks(data);
  };

  const filtered = activeCategory === 'All'
    ? bookmarks
    : bookmarks.filter((b) => b.category === activeCategory);

  const handleDelete = (id) => {
    setBookmarks((prev) => prev.filter((b) => b.id !== id));
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', maxWidth: '1000px', margin: '0 auto' }}>
      {/* Header */}
      <div className="card-panel" style={{ padding: '24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-primary)' }}>
            Saved Content & Bookmarks
          </h2>
          <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            Personal archive of saved explanations, key notes, and flashcard concepts
          </p>
        </div>

        {/* Category Pills */}
        <div style={{ display: 'flex', gap: '8px' }}>
          {['All', 'AI Response', 'Note', 'Flashcard'].map((cat) => (
            <button
              key={cat}
              onClick={() => setActiveCategory(cat)}
              style={{
                padding: '6px 14px',
                borderRadius: '20px',
                border: 'none',
                background: activeCategory === cat ? 'var(--primary)' : 'var(--bg-input)',
                color: activeCategory === cat ? '#FFFFFF' : 'var(--text-muted)',
                fontWeight: activeCategory === cat ? 700 : 500,
                fontSize: '0.8rem',
                cursor: 'pointer',
                transition: 'all 0.15s ease'
              }}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Bookmarks List */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
        {filtered.map((bm) => (
          <div key={bm.id} className="card-panel card-panel-hover" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <span className={`badge ${bm.category === 'AI Response' ? 'badge-green' : bm.category === 'Note' ? 'badge-amber' : 'badge-green'}`}>
                {bm.category}
              </span>
              <button
                onClick={() => handleDelete(bm.id)}
                style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: 'var(--text-muted)' }}
              >
                <Trash2 size={16} />
              </button>
            </div>

            <h3 style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
              {bm.title}
            </h3>

            <p style={{ fontSize: '0.88rem', color: 'var(--text-muted)', lineHeight: '1.6', flex: 1, whiteSpace: 'pre-wrap' }}>
              {bm.content}
            </p>
          </div>
        ))}

        {filtered.length === 0 && (
          <div className="card-panel" style={{ gridColumn: 'span 2', padding: '36px', textAlign: 'center', color: 'var(--text-muted)' }}>
            No saved bookmarks in this category.
          </div>
        )}
      </div>
    </div>
  );
}
