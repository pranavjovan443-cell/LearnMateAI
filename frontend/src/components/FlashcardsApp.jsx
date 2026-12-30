import React, { useState } from 'react';
import { Layers, RotateCw, ChevronLeft, ChevronRight, Bookmark, Sparkles } from 'lucide-react';
import { api } from '../services/api';

export function FlashcardsApp({ subjects = [], activeSubject }) {
  const [topic, setTopic] = useState(activeSubject?.title || 'Data Structures & Algorithms');
  const [loading, setLoading] = useState(false);
  const [cards, setCards] = useState([
    {
      id: 1,
      front: 'What is the Time & Space Complexity of Binary Search?',
      back: 'Time Complexity: O(log n) worst/average case.\nSpace Complexity: O(1) iterative, O(log n) recursive call stack.',
      topic_name: 'Data Structures',
      difficulty: 'medium',
      is_bookmarked: false
    },
    {
      id: 2,
      front: 'What is the main difference between 3NF and BCNF in relational databases?',
      back: 'BCNF requires every determinant to be a candidate key.\n3NF allows non-prime attributes to be functionally dependent on candidate keys.',
      topic_name: 'Database Systems',
      difficulty: 'hard',
      is_bookmarked: true
    },
    {
      id: 3,
      front: 'Define Process Deadlock and the 4 Coffman Conditions.',
      back: 'Deadlock occurs when processes block each other indefinitely.\nConditions: Mutual Exclusion, Hold & Wait, No Preemption, Circular Wait.',
      topic_name: 'Operating Systems',
      difficulty: 'medium',
      is_bookmarked: false
    }
  ]);

  const [currentIndex, setCurrentIndex] = useState(0);
  const [isFlipped, setIsFlipped] = useState(false);

  const currentCard = cards[currentIndex] || cards[0];

  const handleGenerate = async () => {
    setLoading(true);
    const newCards = await api.generateFlashcards(topic, 5);
    setLoading(false);
    if (newCards && newCards.length > 0) {
      setCards(newCards);
      setCurrentIndex(0);
      setIsFlipped(false);
    }
  };

  const toggleBookmark = (cardId) => {
    setCards((prev) =>
      prev.map((c) => (c.id === cardId ? { ...c, is_bookmarked: !c.is_bookmarked } : c))
    );
  };

  const handleRateCard = (rating) => {
    setIsFlipped(false);
    setCurrentIndex((prev) => (prev < cards.length - 1 ? prev + 1 : 0));
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', maxWidth: '800px', margin: '0 auto', width: '100%' }}>
      {/* Config Bar */}
      <div className="card-panel" style={{ padding: '20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-primary)' }}>
            AI Flashcard Study Decks
          </h2>
          <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            Active recall cards with spaced repetition feedback
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          {subjects.length > 0 ? (
            <select
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              className="form-input"
              style={{ width: '220px' }}
            >
              {subjects.map(s => (
                <option key={s.id} value={s.title}>{s.title}</option>
              ))}
              <option value="General Study">General Study</option>
            </select>
          ) : (
            <input
              type="text"
              className="form-input"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="Topic name..."
              style={{ width: '220px' }}
            />
          )}

          <button onClick={handleGenerate} disabled={loading} className="btn-primary">
            <Sparkles size={16} />
            <span>Generate Deck</span>
          </button>
        </div>
      </div>

      {/* Flip Card Container */}
      {currentCard && (
        <div
          onClick={() => setIsFlipped(!isFlipped)}
          className="card-panel"
          style={{
            minHeight: '280px',
            cursor: 'pointer',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between',
            background: isFlipped ? 'var(--primary-light)' : 'var(--bg-card)',
            border: '2px solid ' + (isFlipped ? 'var(--border-focus)' : 'var(--border-subtle)'),
            padding: '28px',
            position: 'relative',
            boxShadow: 'var(--shadow-md)',
            transition: 'all 0.25s ease'
          }}
        >
          {/* Header */}
          <div style={{ width: '100%', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="badge badge-amber">{isFlipped ? 'BACK - ANSWER' : 'FRONT - QUESTION'}</span>
            <button
              onClick={(e) => { e.stopPropagation(); toggleBookmark(currentCard.id); }}
              style={{ background: 'transparent', border: 'none', cursor: 'pointer' }}
            >
              <Bookmark size={20} color={currentCard.is_bookmarked ? 'var(--accent-amber)' : 'var(--text-muted)'} fill={currentCard.is_bookmarked ? 'var(--accent-amber)' : 'none'} />
            </button>
          </div>

          {/* Content */}
          <div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.2rem', fontWeight: 700, color: 'var(--text-primary)', textAlign: 'center', padding: '20px 0', whiteSpace: 'pre-wrap', lineHeight: '1.6' }}>
            {isFlipped ? currentCard.back : currentCard.front}
          </div>

          {/* Footer instruction */}
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px' }}>
            <RotateCw size={14} /> Click anywhere to flip card
          </div>
        </div>
      )}

      {/* Retention Rating Bar */}
      {isFlipped && (
        <div style={{ display: 'flex', gap: '12px', justifyContent: 'center' }}>
          <button onClick={() => handleRateCard('hard')} className="btn-secondary" style={{ background: 'var(--badge-red-bg)', color: 'var(--badge-red-text)', border: 'none' }}>
            Hard (Review Soon)
          </button>
          <button onClick={() => handleRateCard('good')} className="btn-secondary" style={{ background: 'var(--badge-amber-bg)', color: 'var(--badge-amber-text)', border: 'none' }}>
            Good
          </button>
          <button onClick={() => handleRateCard('easy')} className="btn-primary" style={{ background: 'var(--accent-teal)' }}>
            Easy (Mastered)
          </button>
        </div>
      )}

      {/* Card Navigation Controls */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 8px' }}>
        <button
          onClick={() => {
            setIsFlipped(false);
            setCurrentIndex((prev) => (prev > 0 ? prev - 1 : cards.length - 1));
          }}
          className="btn-secondary"
        >
          <ChevronLeft size={18} />
          <span>Previous</span>
        </button>

        <span style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-muted)' }}>
          Card {currentIndex + 1} of {cards.length}
        </span>

        <button
          onClick={() => {
            setIsFlipped(false);
            setCurrentIndex((prev) => (prev < cards.length - 1 ? prev + 1 : 0));
          }}
          className="btn-secondary"
        >
          <span>Next</span>
          <ChevronRight size={18} />
        </button>
      </div>
    </div>
  );
}
