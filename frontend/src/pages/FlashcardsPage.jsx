import React, { useEffect, useState } from 'react';
import { Plus, Trash2, Layers } from 'lucide-react';
import { api, extractError } from '../services/api';
import { Badge, EmptyState, ErrorBanner, PageHeader, Panel, SkeletonRows } from '../components/ui/Primitives';
import { useToast } from '../components/ui/Toast';

export function FlashcardsPage() {
  const toast = useToast();
  const [cards, setCards] = useState([]);
  const [dueOnly, setDueOnly] = useState(false);
  const [topic, setTopic] = useState('Operating Systems');
  const [flipped, setFlipped] = useState({});
  const [manual, setManual] = useState({ front: '', back: '', topic_name: 'General' });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async (onlyDue = dueOnly) => {
    setLoading(true);
    setError('');
    try {
      setCards(await api.listFlashcards(onlyDue));
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(dueOnly); }, [dueOnly]);

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!topic.trim()) return;
    try {
      await api.generateFlashcards({ topic: topic.trim(), count: 5 });
      toast.push(`Generated 5 flashcards for ${topic}.`, 'success');
      load();
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!manual.front.trim() || !manual.back.trim()) return;
    try {
      await api.createFlashcard(manual);
      setManual({ front: '', back: '', topic_name: manual.topic_name });
      toast.push('Card added.', 'success');
      load();
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const review = async (id, rating) => {
    try {
      const updated = await api.reviewFlashcard(id, rating);
      toast.push(`Scheduled next review in ${updated.interval_days} day(s).`, 'info');
      load();
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const remove = async (id) => {
    try {
      await api.deleteFlashcard(id);
      setCards((prev) => prev.filter((c) => c.id !== id));
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  return (
    <div>
      <PageHeader
        title="Flashcards"
        subtitle="Spaced repetition deck powered by the SM-2 scheduling algorithm."
        actions={
          <div className="segmented">
            <button type="button" className={!dueOnly ? 'active' : ''} onClick={() => setDueOnly(false)}>All cards</button>
            <button type="button" className={dueOnly ? 'active' : ''} onClick={() => setDueOnly(true)}>Due now</button>
          </div>
        }
      />

      <ErrorBanner message={error} onRetry={() => load()} />

      <div className="stack" style={{ gap: 20 }}>
        <div className="grid-2">
          <Panel title="Generate deck" padded>
            <form onSubmit={handleGenerate} style={{ display: 'flex', gap: 8 }}>
              <input className="input" value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Topic name..." />
              <button type="submit" className="btn btn-primary">Generate 5</button>
            </form>
          </Panel>
          <Panel title="Create card" padded>
            <form onSubmit={handleCreate} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr auto', gap: 8 }}>
              <input className="input" value={manual.front} onChange={(e) => setManual({ ...manual, front: e.target.value })} placeholder="Front (question)" />
              <input className="input" value={manual.back} onChange={(e) => setManual({ ...manual, back: e.target.value })} placeholder="Back (answer)" />
              <button type="submit" className="btn btn-secondary"><Plus size={14} /></button>
            </form>
          </Panel>
        </div>

        <Panel title={dueOnly ? 'Due for review' : 'Deck'} meta={`${cards.length} card(s)`}>
          {loading ? (
            <SkeletonRows rows={4} />
          ) : cards.length === 0 ? (
            <EmptyState icon={Layers} title={dueOnly ? 'No cards due right now' : 'No flashcards yet'} description="Generate a deck or create a card manually above." />
          ) : (
            <div>
              {cards.map((c) => {
                const isBack = !!flipped[c.id];
                return (
                  <div key={c.id} className="surface-row" style={{ alignItems: 'flex-start', flexWrap: 'wrap', gap: 16 }}>
                    <button
                      type="button"
                      onClick={() => setFlipped((f) => ({ ...f, [c.id]: !f[c.id] }))}
                      style={{ flex: '1 1 340px', background: 'none', border: 'none', textAlign: 'left', cursor: 'pointer', padding: 0 }}
                    >
                      <div className="row" style={{ gap: 6, marginBottom: 4 }}>
                        <Badge>{c.topic_name}</Badge>
                        <span className="tabular" style={{ fontSize: 11, color: 'var(--text-tertiary)' }}>
                          EF {c.ease_factor || 2.5} · Interval {c.interval_days || 0}d
                        </span>
                      </div>
                      <div style={{ fontSize: 13.5, fontWeight: isBack ? 400 : 500, color: isBack ? 'var(--success)' : 'var(--text-primary)' }}>
                        {isBack ? c.back : c.front}
                      </div>
                      <div style={{ fontSize: 11, color: 'var(--text-tertiary)', marginTop: 3 }}>
                        {isBack ? 'Click to show question' : 'Click to reveal answer'}
                      </div>
                    </button>

                    <div className="row" style={{ gap: 4 }}>
                      {['again', 'hard', 'good', 'easy'].map((r) => (
                        <button key={r} type="button" className="btn btn-secondary btn-sm" style={{ textTransform: 'capitalize' }} onClick={() => review(c.id, r)}>
                          {r}
                        </button>
                      ))}
                      <button type="button" className="btn btn-ghost btn-icon btn-sm" onClick={() => remove(c.id)} aria-label="Delete card">
                        <Trash2 size={13} />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </Panel>
      </div>
    </div>
  );
}
