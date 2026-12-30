import React, { useState } from 'react';
import { HelpCircle, Sparkles, Check, XCircle, Award, ArrowRight } from 'lucide-react';
import { api } from '../services/api';

export function QuizCenter({ subjects = [], activeSubject }) {
  const [topic, setTopic] = useState(activeSubject?.title || 'Data Structures & Algorithms');
  const [numQuestions, setNumQuestions] = useState(5);
  const [difficulty, setDifficulty] = useState('Medium');
  const [loading, setLoading] = useState(false);
  const [quiz, setQuiz] = useState(null);
  const [userAnswers, setUserAnswers] = useState({});
  const [result, setResult] = useState(null);

  const handleGenerate = async () => {
    setLoading(true);
    setResult(null);
    setUserAnswers({});
    const newQuiz = await api.generateQuiz(topic, numQuestions, difficulty);
    setLoading(false);
    setQuiz(newQuiz);
  };

  const handleOptionSelect = (questionId, option) => {
    if (result) return;
    setUserAnswers((prev) => ({ ...prev, [questionId]: option }));
  };

  const handleSubmit = async () => {
    if (!quiz) return;
    setLoading(true);
    const evalResult = await api.submitQuiz(quiz.id, userAnswers);
    setLoading(false);
    setResult(evalResult);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', maxWidth: '1000px', margin: '0 auto' }}>
      {/* Quiz Config Panel */}
      <div className="card-panel" style={{ padding: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '20px' }}>
          <div>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-primary)' }}>
              AI Quiz Generator & Practice Arena
            </h2>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
              Generates targeted practice questions with instant scoring & explanations across any subject
            </p>
          </div>
          <button onClick={handleGenerate} disabled={loading} className="btn-primary">
            <Sparkles size={16} />
            <span>{loading ? 'Generating Quiz...' : 'Generate AI Quiz'}</span>
          </button>
        </div>

        {/* Inputs Row */}
        <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr 1fr', gap: '14px' }}>
          <div>
            <label style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 700, display: 'block', marginBottom: '6px' }}>
              Subject / Topic
            </label>
            <div style={{ display: 'flex', gap: '8px' }}>
              {subjects.length > 0 ? (
                <select
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                  className="form-input"
                >
                  {subjects.map(s => (
                    <option key={s.id} value={s.title}>{s.title} ({s.code || 'Custom'})</option>
                  ))}
                  <option value="General Revision">General Revision</option>
                </select>
              ) : (
                <input
                  type="text"
                  className="form-input"
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                  placeholder="e.g. Binary Search Trees, SQL Join Algorithms"
                />
              )}
            </div>
          </div>
          <div>
            <label style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 700, display: 'block', marginBottom: '6px' }}>
              Questions Count
            </label>
            <select
              className="form-input"
              value={numQuestions}
              onChange={(e) => setNumQuestions(Number(e.target.value))}
            >
              <option value={3}>3 Questions</option>
              <option value={5}>5 Questions</option>
              <option value={10}>10 Questions</option>
            </select>
          </div>
          <div>
            <label style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 700, display: 'block', marginBottom: '6px' }}>
              Difficulty Level
            </label>
            <select
              className="form-input"
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
            >
              <option value="Easy">Easy</option>
              <option value="Medium">Medium</option>
              <option value="Hard">Hard</option>
            </select>
          </div>
        </div>
      </div>

      {/* Quiz Runner */}
      {quiz ? (
        <div className="card-panel" style={{ padding: '28px', display: 'flex', flexDirection: 'column', gap: '24px' }}>
          {/* Header */}
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '16px' }}>
            <div>
              <span className="badge badge-amber">{quiz.difficulty}</span>
              <h3 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-primary)', marginTop: '6px' }}>
                {quiz.title}
              </h3>
            </div>
            {result && (
              <div style={{ background: 'var(--badge-green-bg)', border: '1px solid var(--badge-green-text)', borderRadius: 'var(--radius-md)', padding: '10px 18px', display: 'flex', alignItems: 'center', gap: '12px' }}>
                <Award size={24} color="var(--badge-green-text)" />
                <div>
                  <div style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--badge-green-text)' }}>
                    Score: {result.score} / {result.total_questions} ({result.accuracy_percentage}%)
                  </div>
                  <div style={{ fontSize: '0.72rem', color: 'var(--badge-green-text)' }}>Graded Successfully</div>
                </div>
              </div>
            )}
          </div>

          {/* Questions List */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            {quiz.questions.map((q, idx) => {
              const selectedOpt = userAnswers[q.id];
              const isSubmitted = !!result;
              const isCorrect = selectedOpt === q.correct_answer;

              return (
                <div key={q.id} style={{
                  background: 'var(--bg-input)',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: 'var(--radius-md)',
                  padding: '20px'
                }}>
                  <div style={{ fontSize: '0.95rem', fontWeight: 800, color: 'var(--text-primary)', marginBottom: '14px' }}>
                    Question {idx + 1}: {q.question_text}
                  </div>

                  {/* Options Grid */}
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                    {q.options?.map((opt, oIdx) => {
                      const isOptionSelected = selectedOpt === opt;
                      const isTargetCorrect = opt === q.correct_answer;

                      let btnStyle = {
                        background: 'var(--bg-card)',
                        border: '1px solid var(--border-subtle)',
                        color: 'var(--text-primary)'
                      };

                      if (isOptionSelected) {
                        btnStyle = {
                          background: 'var(--primary-light)',
                          border: '1px solid var(--border-focus)',
                          color: 'var(--primary)'
                        };
                      }

                      if (isSubmitted) {
                        if (isTargetCorrect) {
                          btnStyle = {
                            background: 'var(--badge-green-bg)',
                            border: '1px solid var(--badge-green-text)',
                            color: 'var(--badge-green-text)'
                          };
                        } else if (isOptionSelected && !isCorrect) {
                          btnStyle = {
                            background: 'var(--badge-red-bg)',
                            border: '1px solid var(--badge-red-text)',
                            color: 'var(--badge-red-text)'
                          };
                        }
                      }

                      return (
                        <button
                          key={oIdx}
                          onClick={() => handleOptionSelect(q.id, opt)}
                          disabled={isSubmitted}
                          style={{
                            padding: '12px 16px',
                            borderRadius: 'var(--radius-sm)',
                            ...btnStyle,
                            fontSize: '0.88rem',
                            fontWeight: 600,
                            textAlign: 'left',
                            cursor: isSubmitted ? 'default' : 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between',
                            transition: 'all 0.15s ease'
                          }}
                        >
                          <span>{opt}</span>
                          {isSubmitted && isTargetCorrect && <Check size={16} color="var(--badge-green-text)" />}
                          {isSubmitted && isOptionSelected && !isCorrect && <XCircle size={16} color="var(--badge-red-text)" />}
                        </button>
                      );
                    })}
                  </div>

                  {/* Explanation box after submission */}
                  {isSubmitted && (
                    <div style={{
                      marginTop: '14px',
                      background: 'var(--primary-light)',
                      border: '1px solid var(--border-focus)',
                      borderRadius: 'var(--radius-sm)',
                      padding: '12px',
                      fontSize: '0.85rem',
                      color: 'var(--text-primary)'
                    }}>
                      <strong style={{ color: 'var(--primary)' }}>Explanation:</strong> {q.explanation}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* Action Bar */}
          {!result && (
            <button
              onClick={handleSubmit}
              disabled={Object.keys(userAnswers).length === 0}
              className="btn-primary"
              style={{ alignSelf: 'flex-end', padding: '12px 28px' }}
            >
              <span>Submit & Grade Test</span>
              <ArrowRight size={18} />
            </button>
          )}
        </div>
      ) : (
        <div className="card-panel" style={{ padding: '36px', textAlign: 'center', color: 'var(--text-muted)' }}>
          Click "Generate AI Quiz" above to build a custom test deck for your chosen subject.
        </div>
      )}
    </div>
  );
}
