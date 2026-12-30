import React, { useEffect, useState } from 'react';
import { Network, Plus, Target, CheckCircle2, Circle, Sparkles } from 'lucide-react';
import { api, extractError } from '../services/api';

function KnowledgeGraphSvg({ graph }) {
  const nodes = (graph?.nodes || []).slice(0, 26);
  const edges = graph?.edges || [];
  if (nodes.length === 0) {
    return <div className="empty-state">Add subjects & topics to visualize your AI Knowledge Graph.</div>;
  }
  const width = 820;
  const height = 360;
  const cx = width / 2;
  const cy = height / 2;

  const placed = {};
  nodes.forEach((n, idx) => {
    const angle = (idx / Math.max(1, nodes.length)) * Math.PI * 2;
    const radius = n.kind === 'subject' ? 115 : 155;
    placed[n.id] = {
      ...n,
      x: cx + Math.cos(angle) * radius * 1.55,
      y: cy + Math.sin(angle) * radius * 0.88,
    };
  });

  return (
    <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', height: 340, background: '#050812', borderRadius: 14, border: '1px solid var(--border)' }}>
      {edges.map((e, i) => {
        const s = placed[e.source];
        const t = placed[e.target];
        if (!s || !t) return null;
        return (
          <line
            key={i}
            x1={s.x} y1={s.y} x2={t.x} y2={t.y}
            stroke={e.label === 'prerequisite' ? 'rgba(139,92,246,0.5)' : 'rgba(148,163,184,0.22)'}
            strokeWidth={e.label === 'prerequisite' ? 1.8 : 1.1}
            strokeDasharray={e.label === 'prerequisite' ? '4 3' : undefined}
          />
        );
      })}
      {Object.values(placed).map((n) => (
        <g key={n.id}>
          <circle cx={n.x} cy={n.y} r={n.kind === 'subject' ? 18 : 12} fill={n.color || '#6366F1'} fillOpacity="0.88" stroke="#0F172A" strokeWidth="2" />
          <text x={n.x} y={n.y + (n.kind === 'subject' ? 31 : 24)} textAnchor="middle" fill="#E2E8F0" fontSize="10" fontWeight="600">
            {n.label.length > 18 ? `${n.label.slice(0, 17)}…` : n.label}
          </text>
          <text x={n.x} y={n.y + 4} textAnchor="middle" fill="#fff" fontSize="8" fontWeight="700">
            {Math.round(n.mastery || 0)}%
          </text>
        </g>
      ))}
    </svg>
  );
}

export function RoadmapPage() {
  const [graph, setGraph] = useState({ nodes: [], edges: [] });
  const [recs, setRecs] = useState([]);
  const [goals, setGoals] = useState([]);
  const [goalTitle, setGoalTitle] = useState('');
  const [subjTitle, setSubjTitle] = useState('');
  const [error, setError] = useState('');

  const load = async () => {
    try {
      const [g, r, gl] = await Promise.all([api.knowledgeGraph(), api.recommendations(), api.listGoals()]);
      setGraph(g);
      setRecs(r.recommendations || []);
      setGoals(gl);
    } catch (err) {
      setError(extractError(err));
    }
  };

  useEffect(() => { load(); }, []);

  const addGoal = async (e) => {
    e.preventDefault();
    if (!goalTitle.trim()) return;
    try {
      await api.createGoal({ title: goalTitle, priority: 'high' });
      setGoalTitle('');
      load();
    } catch (err) { setError(extractError(err)); }
  };

  const toggleGoal = async (id) => {
    try { await api.toggleGoal(id); load(); } catch (err) { setError(extractError(err)); }
  };

  const addSubject = async (e) => {
    e.preventDefault();
    if (!subjTitle.trim()) return;
    try {
      await api.createSubject({ title: subjTitle, code: subjTitle.slice(0, 4).toUpperCase(), color: '#8B5CF6' });
      setSubjTitle('');
      load();
    } catch (err) { setError(extractError(err)); }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }} className="animate-in">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
        <div>
          <h1 style={{ fontSize: '1.6rem', fontWeight: 800 }}>Learning Roadmap & AI Knowledge Graph</h1>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.86rem' }}>Visual concept dependencies, weak-topic prerequisites, and personalized learning goals.</p>
        </div>
        <form onSubmit={addSubject} style={{ display: 'flex', gap: 8 }}>
          <input className="lm-input" value={subjTitle} onChange={(e) => setSubjTitle(e.target.value)} placeholder="Add new subject..." style={{ width: 190 }} />
          <button className="btn-brand" type="submit"><Plus size={14} /> Subject</button>
        </form>
      </div>

      {error && <div className="alert-error">{error}</div>}

      {/* Knowledge Graph */}
      <div className="glass-card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10, flexWrap: 'wrap', gap: 8 }}>
          <h3 style={{ fontSize: '1rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 7 }}><Network size={16} color="#A78BFA" /> AI Knowledge Graph (Subjects & Prerequisite Edges)</h3>
          <div style={{ display: 'flex', gap: 8, fontSize: '0.73rem' }}>
            <span className="pill pill-rose">Weak (&lt;55%)</span>
            <span className="pill pill-blue">In Progress</span>
            <span className="pill pill-green">Mastered (≥75%)</span>
          </div>
        </div>
        <KnowledgeGraphSvg graph={graph} />
      </div>

      <div className="grid-2">
        {/* Recommendations */}
        <div className="glass-card">
          <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 7 }}><Sparkles size={16} color="#60A5FA" /> Personalized Next-Step Recommendations</h3>
          {recs.length === 0 ? (
            <div className="empty-state">No weak topics detected. Keep taking quizzes to calibrate recommendations!</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {recs.map((r) => (
                <div key={r.topic_id} style={{ padding: 12, borderRadius: 12, background: 'var(--bg-input)', border: '1px solid var(--border)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                    <strong style={{ fontSize: '0.88rem' }}>{r.topic_title}</strong>
                    <span className="pill pill-amber">{r.mastery_level}% · Target {r.difficulty_target}</span>
                  </div>
                  <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>{r.subject} — {r.recommended_action}</div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Learning Goals */}
        <div className="glass-card">
          <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 7 }}><Target size={16} color="#34D399" /> Learning Goals</h3>
          <form onSubmit={addGoal} style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
            <input className="lm-input" value={goalTitle} onChange={(e) => setGoalTitle(e.target.value)} placeholder="e.g., Master Graph Algorithms by Friday" />
            <button className="btn-brand" type="submit"><Plus size={14} /></button>
          </form>
          {goals.length === 0 ? (
            <div className="empty-state">No learning goals saved yet.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 7 }}>
              {goals.map((g) => (
                <div key={g.id} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '9px 12px', borderRadius: 10, background: 'var(--bg-input)', border: '1px solid var(--border)' }}>
                  <button onClick={() => toggleGoal(g.id)} style={{ display: 'flex', alignItems: 'center', gap: 8, background: 'none', border: 'none', color: g.status === 'completed' ? '#34D399' : '#E2E8F0', cursor: 'pointer', fontSize: '0.85rem' }}>
                    {g.status === 'completed' ? <CheckCircle2 size={16} /> : <Circle size={16} />}
                    <span style={{ textDecoration: g.status === 'completed' ? 'line-through' : 'none' }}>{g.title}</span>
                  </button>
                  <span className="pill pill-purple">{g.priority}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
