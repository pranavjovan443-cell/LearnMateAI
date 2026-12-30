import React, { useState, useEffect } from 'react';
import { Send, Bot, Sparkles, HelpCircle, Code, ChevronRight, Bookmark, Check, BookOpen } from 'lucide-react';
import { api } from '../services/api';

export function AITutorChat({ subjects = [], activeSubject }) {
  const [selectedSubject, setSelectedSubject] = useState(activeSubject);
  const [level, setLevel] = useState('beginner');
  const [prompt, setPrompt] = useState('');
  const [loading, setLoading] = useState(false);
  const [savedIds, setSavedIds] = useState(new Set());
  const [messages, setMessages] = useState([
    {
      id: 1,
      sender: 'assistant',
      content: '🤖 **Welcome to your Universal AI Tutor & Chatbot!**\n\nI can answer **EVERY question** across all subjects: Mathematics, Physics, Chemistry, Biology, Computer Science, Economics, History, Psychology, and more.\n\nSelect your subject and target depth level (Beginner, Intermediate, or Advanced) above, or simply ask any question below!',
      code_snippet: null,
      follow_ups: [
        'Solve x^2 - 5x + 6 = 0 step by step',
        'Explain Newton\'s 2nd Law of Motion & F=ma',
        'What is the Law of Supply & Demand in Economics?',
        'How does Binary Search work in Python?'
      ],
      practice_question: null
    }
  ]);

  useEffect(() => {
    if (activeSubject) setSelectedSubject(activeSubject);
  }, [activeSubject]);

  const handleSend = async (queryText) => {
    const textToSend = queryText || prompt;
    if (!textToSend.trim()) return;

    const userMsg = { id: Date.now(), sender: 'user', content: textToSend };
    setMessages((prev) => [...prev, userMsg]);
    if (!queryText) setPrompt('');
    setLoading(true);

    const subjectId = selectedSubject ? selectedSubject.id : null;
    const resp = await api.sendChatQuery(textToSend, level, null, subjectId);
    setLoading(false);

    if (resp && resp.messages && resp.messages.length > 0) {
      const lastMsg = resp.messages[resp.messages.length - 1];
      setMessages((prev) => [...prev, lastMsg]);
    }
  };

  const handleSaveBookmark = async (msg) => {
    try {
      await api.addBookmark({
        title: `AI Note: ${msg.content.slice(0, 30)}...`,
        category: 'AI Response',
        content: msg.content
      });
      setSavedIds((prev) => new Set([...prev, msg.id]));
    } catch (err) {
      console.error("Bookmark error", err);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 120px)', gap: '16px' }}>
      {/* Header & Controls */}
      <div className="card-panel" style={{ padding: '16px 24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ width: '40px', height: '40px', borderRadius: '12px', background: 'var(--primary-light)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Bot size={22} />
          </div>
          <div>
            <h2 style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
              AI Tutor & Doubt Solver
            </h2>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginTop: '2px' }}>
              <BookOpen size={12} color="var(--primary)" />
              <select
                value={selectedSubject?.id || 'all'}
                onChange={(e) => {
                  const val = e.target.value;
                  if (val === 'all') setSelectedSubject(null);
                  else setSelectedSubject(subjects.find(s => s.id === Number(val)));
                }}
                className="form-input"
                style={{ border: 'none', background: 'transparent', padding: 0, fontWeight: 700, fontSize: '0.78rem', color: 'var(--primary)', cursor: 'pointer' }}
              >
                <option value="all">Subject: All Curriculum Fields</option>
                {subjects.map(s => (
                  <option key={s.id} value={s.id}>Subject: {s.title} ({s.code || 'Custom'})</option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {/* Level Toggle Pills */}
        <div style={{ display: 'flex', gap: '6px', background: 'var(--bg-input)', padding: '4px', borderRadius: 'var(--radius-md)' }}>
          {[
            { id: 'beginner', label: '🌱 Beginner' },
            { id: 'intermediate', label: '🧠 Intermediate' },
            { id: 'advanced', label: '🚀 Advanced' }
          ].map((item) => (
            <button
              key={item.id}
              onClick={() => setLevel(item.id)}
              style={{
                padding: '6px 14px',
                borderRadius: '8px',
                border: 'none',
                background: level === item.id ? 'var(--primary)' : 'transparent',
                color: level === item.id ? '#FFFFFF' : 'var(--text-muted)',
                fontWeight: level === item.id ? 700 : 500,
                fontSize: '0.8rem',
                cursor: 'pointer',
                transition: 'all 0.2s ease'
              }}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      {/* Messages Thread */}
      <div className="card-panel" style={{ flex: 1, padding: '24px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '20px' }}>
        {messages.map((msg, idx) => (
          <div
            key={idx}
            style={{
              display: 'flex',
              gap: '14px',
              alignSelf: msg.sender === 'user' ? 'flex-end' : 'flex-start',
              maxWidth: '85%'
            }}
          >
            {msg.sender === 'assistant' && (
              <div style={{ width: '36px', height: '36px', borderRadius: '50%', background: 'var(--primary)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                <Sparkles size={18} color="white" />
              </div>
            )}

            <div style={{
              background: msg.sender === 'user' ? 'var(--primary-light)' : 'var(--bg-input)',
              border: '1px solid ' + (msg.sender === 'user' ? 'var(--border-focus)' : 'var(--border-subtle)'),
              borderRadius: msg.sender === 'user' ? '16px 16px 4px 16px' : '16px 16px 16px 4px',
              padding: '16px 20px',
              color: 'var(--text-primary)',
              fontSize: '0.92rem',
              lineHeight: '1.6',
              position: 'relative'
            }}>
              <div style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>

              {/* Code Snippet Box */}
              {msg.code_snippet && (
                <div style={{ marginTop: '14px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}><Code size={14} /> Example Breakdown</span>
                    <span style={{ fontWeight: 700, color: 'var(--primary)' }}>Code / Trace</span>
                  </div>
                  <pre className="code-block">
                    <code>{msg.code_snippet}</code>
                  </pre>
                </div>
              )}

              {/* Practice Question */}
              {msg.practice_question && (
                <div style={{ marginTop: '14px', background: 'var(--badge-green-bg)', border: '1px solid var(--badge-green-text)', borderRadius: 'var(--radius-sm)', padding: '12px' }}>
                  <div style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--badge-green-text)', marginBottom: '4px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <HelpCircle size={14} /> Active Recall Check
                  </div>
                  <div style={{ fontSize: '0.85rem', color: 'var(--badge-green-text)' }}>{msg.practice_question}</div>
                </div>
              )}

              {/* Save Bookmark Button & Follow-ups */}
              <div style={{ marginTop: '16px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '10px' }}>
                {msg.sender === 'assistant' && (
                  <button
                    onClick={() => handleSaveBookmark(msg)}
                    style={{
                      background: 'none',
                      border: 'none',
                      color: savedIds.has(msg.id) ? 'var(--badge-green-text)' : 'var(--text-muted)',
                      fontSize: '0.78rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '4px'
                    }}
                  >
                    {savedIds.has(msg.id) ? <Check size={14} /> : <Bookmark size={14} />}
                    {savedIds.has(msg.id) ? 'Saved' : 'Save Answer'}
                  </button>
                )}

                {msg.follow_ups && msg.follow_ups.length > 0 && (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                    {msg.follow_ups.map((chip, cIdx) => (
                      <button
                        key={cIdx}
                        onClick={() => handleSend(chip)}
                        style={{
                          background: 'var(--primary-light)',
                          border: '1px solid var(--primary)',
                          color: 'var(--primary)',
                          borderRadius: '20px',
                          padding: '4px 10px',
                          fontSize: '0.75rem',
                          fontWeight: 600,
                          cursor: 'pointer',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '4px'
                        }}
                      >
                        <span>{chip}</span>
                        <ChevronRight size={12} />
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        ))}

        {loading && (
          <div style={{ display: 'flex', gap: '10px', alignItems: 'center', color: 'var(--text-muted)', fontSize: '0.85rem' }}>
            <div style={{ width: '28px', height: '28px', borderRadius: '50%', background: 'var(--primary)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Sparkles size={14} color="white" />
            </div>
            <span>AI Tutor is generating answer for {selectedSubject?.title || 'Selected Subject'}...</span>
          </div>
        )}
      </div>

      {/* Input Bar */}
      <div className="card-panel" style={{ padding: '10px 16px', display: 'flex', alignItems: 'center', gap: '12px' }}>
        <input
          type="text"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          placeholder={`Ask a doubt in ${selectedSubject?.title || 'any subject'} (${level} mode)...`}
          style={{
            flex: 1,
            background: 'transparent',
            border: 'none',
            outline: 'none',
            color: 'var(--text-primary)',
            fontSize: '0.92rem'
          }}
        />
        <button
          onClick={() => handleSend()}
          disabled={loading || !prompt.trim()}
          className="btn-primary"
          style={{ padding: '8px 16px', borderRadius: 'var(--radius-md)' }}
        >
          <Send size={16} />
        </button>
      </div>
    </div>
  );
}
