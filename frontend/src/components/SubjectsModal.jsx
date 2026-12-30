import React, { useState, useEffect } from 'react';
import { BookOpen, Plus, Trash2, X, Check, Sparkles, Layers, RefreshCw } from 'lucide-react';
import { api } from '../services/api';

const PRESET_TEMPLATES = [
  { title: "Artificial Intelligence & ML", code: "CS401", color: "#8B5CF6", description: "Supervised Learning, Neural Networks & Deep Learning" },
  { title: "Linear Algebra & Calculus", code: "MATH201", color: "#EC4899", description: "Matrices, Eigenvalues, Vector Spaces & Derivatives" },
  { title: "Classical & Quantum Physics", code: "PHYS101", color: "#EF4444", description: "Newton's Laws, Electromagnetism & Thermodynamics" },
  { title: "General & Organic Chemistry", code: "CHEM101", color: "#14B8A6", description: "Chemical Bonding, Reactions & Stoichiometry" },
  { title: "Cell Biology & Genetics", code: "BIO101", color: "#22C55E", description: "DNA Replication, Cellular Respiration & Evolution" },
  { title: "Micro & Macroeconomics", code: "ECON101", color: "#F97316", description: "Supply & Demand, GDP, Inflation & Fiscal Policy" },
  { title: "World History & Civilizations", code: "HIST101", color: "#A855F7", description: "Ancient Empires, Industrial Era & Modern Conflict" },
  { title: "General Psychology", code: "PSY101", color: "#06B6D4", description: "Memory Systems, Behaviorism & Cognitive Science" },
  { title: "Financial Accounting & Finance", code: "FIN201", color: "#3B82F6", description: "Balance Sheets, Cash Flow Valuation & Capital" },
  { title: "Operating Systems", code: "CS301", color: "#F59E0B", description: "Processes, Memory Paging, Deadlocks & Files" }
];

export function SubjectsModal({ isOpen, onClose, onSubjectsChanged }) {
  const [subjects, setSubjects] = useState([]);
  const [title, setTitle] = useState('');
  const [code, setCode] = useState('');
  const [color, setColor] = useState('#4F46E5');
  const [description, setDescription] = useState('');
  const [loading, setLoading] = useState(false);
  const [seeding, setSeeding] = useState(false);

  const colors = [
    '#4F46E5', '#0EA5E9', '#10B981', '#F59E0B', 
    '#EC4899', '#8B5CF6', '#EF4444', '#14B8A6'
  ];

  useEffect(() => {
    if (isOpen) loadSubjects();
  }, [isOpen]);

  const loadSubjects = async () => {
    const data = await api.getSubjects();
    setSubjects(data);
  };

  const handleCreate = async (e) => {
    if (e) e.preventDefault();
    if (!title.trim()) return;
    setLoading(true);
    await api.createSubject({ title, code, color, description });
    setLoading(false);
    setTitle('');
    setCode('');
    setDescription('');
    loadSubjects();
    if (onSubjectsChanged) onSubjectsChanged();
  };

  const handleAddPreset = async (preset) => {
    setLoading(true);
    await api.createSubject(preset);
    setLoading(false);
    loadSubjects();
    if (onSubjectsChanged) onSubjectsChanged();
  };

  const handleSeedAllDefaults = async () => {
    setSeeding(true);
    const updated = await api.seedDefaultSubjects();
    setSubjects(updated);
    setSeeding(false);
    if (onSubjectsChanged) onSubjectsChanged();
  };

  const handleDelete = async (id) => {
    await api.deleteSubject(id);
    loadSubjects();
    if (onSubjectsChanged) onSubjectsChanged();
  };

  if (!isOpen) return null;

  const existingTitles = new Set(subjects.map(s => s.title.toLowerCase().strip ? s.title.toLowerCase().strip() : s.title.toLowerCase()));

  return (
    <div className="modal-overlay">
      <div className="card-panel" style={{ width: '720px', maxWidth: '94vw', maxHeight: '90vh', display: 'flex', flexDirection: 'column', position: 'relative' }}>
        <button onClick={onClose} style={{ position: 'absolute', top: '16px', right: '16px', background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}>
          <X size={20} />
        </button>

        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{ width: '40px', height: '40px', borderRadius: '12px', background: 'var(--primary-light)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <BookOpen size={22} />
            </div>
            <div>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                Subject & Curriculum Hub
              </h2>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                Add subjects across STEM, Humanities, Business, and Computer Science
              </p>
            </div>
          </div>

          <button 
            onClick={handleSeedAllDefaults} 
            disabled={seeding}
            className="btn-primary" 
            style={{ padding: '6px 12px', fontSize: '0.78rem', background: 'var(--badge-green-bg)', color: 'var(--badge-green-text)', border: '1px solid var(--badge-green-text)' }}
          >
            <RefreshCw size={14} className={seeding ? "spin" : ""} /> {seeding ? "Seeding..." : "Seed All Standard Subjects"}
          </button>
        </div>

        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '20px', paddingRight: '4px' }}>
          
          {/* Preset Subjects Catalog Grid */}
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 800, textTransform: 'uppercase', color: 'var(--primary)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Sparkles size={14} /> Quick Add Subject Catalog
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(210px, 1fr))', gap: '10px' }}>
              {PRESET_TEMPLATES.map((preset, idx) => {
                const isAdded = subjects.some(s => s.title.toLowerCase() === preset.title.toLowerCase());
                return (
                  <div key={idx} style={{ padding: '12px', borderRadius: 'var(--radius-md)', background: 'var(--bg-input)', border: '1px solid var(--border-subtle)', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '4px' }}>
                        <div style={{ width: '10px', height: '10px', borderRadius: '50%', background: preset.color }} />
                        <span style={{ fontWeight: 800, fontSize: '0.82rem', color: 'var(--text-primary)' }}>{preset.title}</span>
                      </div>
                      <p style={{ fontSize: '0.73rem', color: 'var(--text-muted)', lineHeight: '1.3' }}>{preset.description}</p>
                    </div>

                    <button 
                      onClick={() => handleAddPreset(preset)}
                      disabled={isAdded || loading}
                      style={{
                        marginTop: '8px',
                        padding: '4px 8px',
                        borderRadius: '6px',
                        border: 'none',
                        background: isAdded ? 'transparent' : preset.color,
                        color: isAdded ? 'var(--badge-green-text)' : '#FFFFFF',
                        fontSize: '0.72rem',
                        fontWeight: 700,
                        cursor: isAdded ? 'default' : 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        justify: 'center',
                        gap: '4px'
                      }}
                    >
                      {isAdded ? <Check size={12} /> : <Plus size={12} />}
                      {isAdded ? 'Added' : 'Add Subject'}
                    </button>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Create Custom Subject Form */}
          <form onSubmit={handleCreate} style={{ background: 'var(--bg-input)', padding: '16px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)', display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <div style={{ fontWeight: 700, fontSize: '0.88rem', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Layers size={16} /> Create Custom Subject
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '10px' }}>
              <input
                type="text"
                required
                placeholder="Subject Name (e.g. Organic Chemistry, Quantum Mechanics)"
                className="form-input"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
              <input
                type="text"
                placeholder="Code (e.g. CHEM201)"
                className="form-input"
                value={code}
                onChange={(e) => setCode(e.target.value)}
              />
            </div>

            <input
              type="text"
              placeholder="Brief description or curriculum focus..."
              className="form-input"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />

            {/* Color selector */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 700 }}>Theme Color:</span>
                {colors.map((c) => (
                  <button
                    key={c}
                    type="button"
                    onClick={() => setColor(c)}
                    style={{
                      width: '22px', height: '22px', borderRadius: '50%', background: c, border: color === c ? '2px solid var(--text-primary)' : 'none', cursor: 'pointer'
                    }}
                  />
                ))}
              </div>

              <button type="submit" disabled={loading} className="btn-primary" style={{ padding: '6px 16px', fontSize: '0.82rem' }}>
                <Plus size={16} /> Add Custom Subject
              </button>
            </div>
          </form>

          {/* Active Subjects List */}
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 800, textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '10px' }}>
              Your Active Subjects ({subjects.length})
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {subjects.map((sub) => (
                <div key={sub.id} style={{ padding: '12px 16px', borderRadius: 'var(--radius-md)', background: 'var(--bg-input)', border: '1px solid var(--border-subtle)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                    <div style={{ width: '10px', height: '32px', borderRadius: '4px', background: sub.color || 'var(--primary)' }} />
                    <div>
                      <div style={{ fontWeight: 800, fontSize: '0.9rem', color: 'var(--text-primary)' }}>
                        {sub.title} {sub.code ? `(${sub.code})` : ''}
                      </div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                        {sub.description || 'Active Learning Subject'}
                      </div>
                    </div>
                  </div>

                  <button onClick={() => handleDelete(sub.id)} style={{ background: 'none', border: 'none', color: 'var(--badge-red-text)', cursor: 'pointer', padding: '6px' }}>
                    <Trash2 size={16} />
                  </button>
                </div>
              ))}
            </div>
          </div>

        </div>
      </div>
    </div>
  );
}
