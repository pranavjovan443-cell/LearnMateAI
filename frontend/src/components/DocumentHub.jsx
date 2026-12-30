import React, { useState, useEffect } from 'react';
import { Upload, FileText, CheckCircle, Zap, BookOpen, MessageSquare, Layers, HelpCircle, ArrowRight } from 'lucide-react';
import { api } from '../services/api';

export function DocumentHub({ onNavigate }) {
  const [documents, setDocuments] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [activeTab, setActiveTab] = useState('short');
  const [uploading, setUploading] = useState(false);
  const [docQuery, setDocQuery] = useState('');
  const [docAnswers, setDocAnswers] = useState([]);
  const [answering, setAnswering] = useState(false);

  useEffect(() => {
    loadDocuments();
  }, []);

  const loadDocuments = async () => {
    const docs = await api.getDocuments();
    setDocuments(docs);
    if (docs.length > 0 && !selectedDoc) {
      setSelectedDoc(docs[0]);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);
    formData.append('title', file.name);

    const newDoc = await api.uploadDocument(formData);
    setUploading(false);
    setDocuments((prev) => [newDoc, ...prev]);
    setSelectedDoc(newDoc);
  };

  const handleDocQuestion = async () => {
    if (!docQuery.trim() || !selectedDoc) return;
    const qText = docQuery;
    setDocQuery('');
    setAnswering(true);

    const resp = await api.sendChatQuery(qText, "intermediate", null, selectedDoc.subject_id);
    setAnswering(false);
    if (resp && resp.messages) {
      const assistantMsg = resp.messages[resp.messages.length - 1];
      setDocAnswers((prev) => [...prev, { q: qText, a: assistantMsg.content }]);
    }
  };

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: '24px', height: 'calc(100vh - 120px)' }}>
      {/* Left Column: Upload Box & Library */}
      <div className="card-panel" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <h3 style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
          Study Material Library
        </h3>

        {/* Upload Box */}
        <label style={{
          border: '2px dashed var(--border-focus)',
          borderRadius: 'var(--radius-md)',
          padding: '20px 14px',
          textAlign: 'center',
          cursor: 'pointer',
          background: 'var(--primary-light)',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: '8px',
          transition: 'all 0.2s ease'
        }}>
          <Upload size={24} color="var(--primary)" />
          <div style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-primary)' }}>
            {uploading ? 'Parsing PDF & Analyzing...' : 'Upload PDF / TXT / DOCX'}
          </div>
          <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
            Extracts summaries, exam cheat sheets & key points
          </div>
          <input type="file" accept=".pdf,.txt,.docx" onChange={handleFileUpload} style={{ display: 'none' }} />
        </label>

        {/* Document List */}
        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {documents.map((doc) => (
            <div
              key={doc.id}
              onClick={() => setSelectedDoc(doc)}
              style={{
                padding: '12px 14px',
                borderRadius: 'var(--radius-md)',
                background: selectedDoc?.id === doc.id ? 'var(--primary-light)' : 'var(--bg-input)',
                border: '1px solid ' + (selectedDoc?.id === doc.id ? 'var(--border-focus)' : 'var(--border-subtle)'),
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '12px'
              }}
            >
              <FileText size={20} color={selectedDoc?.id === doc.id ? 'var(--primary)' : 'var(--text-muted)'} />
              <div style={{ overflow: 'hidden' }}>
                <div style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-primary)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {doc.title}
                </div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                  {doc.file_type?.toUpperCase()} • {(doc.file_size / 1024).toFixed(0)} KB
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Right Column: AI Document Workspace */}
      {selectedDoc ? (
        <div className="card-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '20px', overflowY: 'auto' }}>
          {/* Document Header */}
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '16px' }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span className="badge badge-green">{selectedDoc.file_type?.toUpperCase()}</span>
                <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-primary)' }}>
                  {selectedDoc.title}
                </h2>
              </div>
              <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '4px' }}>
                RAG Document Intelligence & AI Summarization Workspace
              </p>
            </div>

            {/* Quick Generator Actions */}
            <div style={{ display: 'flex', gap: '8px' }}>
              <button onClick={() => onNavigate('quizzes')} className="btn-secondary" style={{ fontSize: '0.8rem' }}>
                <HelpCircle size={14} /> Generate Quiz
              </button>
              <button onClick={() => onNavigate('flashcards')} className="btn-secondary" style={{ fontSize: '0.8rem' }}>
                <Layers size={14} /> Flashcards
              </button>
              <button onClick={() => onNavigate('chat')} className="btn-primary" style={{ fontSize: '0.8rem' }}>
                <MessageSquare size={14} /> Ask AI
              </button>
            </div>
          </div>

          {/* Navigation Tabs */}
          <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '10px' }}>
            {[
              { id: 'short', label: 'Overview Summary', icon: BookOpen },
              { id: 'detailed', label: 'Detailed Analysis', icon: FileText },
              { id: 'exam', label: '⚡ Exam Cheat Sheet', icon: Zap },
              { id: 'keypoints', label: 'Key Concepts', icon: CheckCircle },
              { id: 'qna', label: 'Document Q&A', icon: MessageSquare }
            ].map((tab) => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  style={{
                    padding: '8px 14px',
                    borderRadius: 'var(--radius-sm)',
                    border: 'none',
                    background: isActive ? 'var(--primary-light)' : 'transparent',
                    color: isActive ? 'var(--primary)' : 'var(--text-muted)',
                    fontWeight: isActive ? 700 : 500,
                    fontSize: '0.85rem',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px'
                  }}
                >
                  <Icon size={16} />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </div>

          {/* Tab Content */}
          <div style={{ flex: 1, fontSize: '0.95rem', color: 'var(--text-primary)', lineHeight: '1.7' }}>
            {activeTab === 'short' && (
              <div style={{ background: 'var(--bg-input)', padding: '20px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)' }}>
                {selectedDoc.summary_short}
              </div>
            )}

            {activeTab === 'detailed' && (
              <div style={{ background: 'var(--bg-input)', padding: '20px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)', whiteSpace: 'pre-wrap' }}>
                {selectedDoc.summary_detailed}
              </div>
            )}

            {activeTab === 'exam' && (
              <div style={{ background: 'var(--badge-amber-bg)', padding: '20px', borderRadius: 'var(--radius-md)', border: '1px solid var(--badge-amber-text)', whiteSpace: 'pre-wrap', color: 'var(--badge-amber-text)', fontWeight: 600 }}>
                {selectedDoc.summary_exam}
              </div>
            )}

            {activeTab === 'keypoints' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {selectedDoc.key_points?.map((point, idx) => (
                  <div key={idx} style={{ display: 'flex', alignItems: 'flex-start', gap: '12px', background: 'var(--bg-input)', padding: '14px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)' }}>
                    <CheckCircle size={18} color="var(--accent-teal)" style={{ marginTop: '2px', flexShrink: 0 }} />
                    <div style={{ fontWeight: 600 }}>{point}</div>
                  </div>
                ))}
              </div>
            )}

            {activeTab === 'qna' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <input
                    type="text"
                    className="form-input"
                    placeholder={`Ask a question specifically about ${selectedDoc.title}...`}
                    value={docQuery}
                    onChange={(e) => setDocQuery(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleDocQuestion()}
                  />
                  <button onClick={handleDocQuestion} disabled={answering || !docQuery.trim()} className="btn-primary">
                    {answering ? 'Searching...' : 'Ask'}
                  </button>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  {docAnswers.map((item, i) => (
                    <div key={i} style={{ background: 'var(--bg-input)', padding: '14px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)' }}>
                      <div style={{ fontWeight: 700, color: 'var(--primary)', marginBottom: '4px' }}>Q: {item.q}</div>
                      <div style={{ fontSize: '0.88rem', color: 'var(--text-primary)', whiteSpace: 'pre-wrap' }}>{item.a}</div>
                    </div>
                  ))}
                  {docAnswers.length === 0 && (
                    <div style={{ textAlign: 'center', padding: '30px', color: 'var(--text-muted)', fontSize: '0.85rem' }}>
                      Type any doubt above to query this document using Semantic RAG search.
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="card-panel" style={{ padding: '32px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>
          Select or upload a document to view summaries
        </div>
      )}
    </div>
  );
}
