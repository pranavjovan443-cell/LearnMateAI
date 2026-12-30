import React, { useEffect, useState } from 'react';
import { GitBranch, PenTool } from 'lucide-react';
import { api, extractError } from '../services/api';
import { CodeBlock } from '../components/ui/CodeBlock';
import { Badge, EmptyState, ErrorBanner, PageHeader, Panel, Tabs } from '../components/ui/Primitives';

function ConceptGraph({ graph }) {
  const nodes = (graph?.nodes || []).slice(0, 24);
  const edges = graph?.edges || [];
  if (!nodes.length) {
    return <EmptyState icon={GitBranch} title="No concept nodes yet" description="Add subjects and topics in My Learning to generate the dependency map." />;
  }
  const W = 900;
  const H = 400;
  const cx = W / 2;
  const cy = H / 2;
  const placed = {};
  nodes.forEach((n, i) => {
    const angle = (i / Math.max(1, nodes.length)) * Math.PI * 2 - Math.PI / 2;
    const rx = n.kind === 'subject' ? 190 : 340;
    const ry = n.kind === 'subject' ? 105 : 162;
    placed[n.id] = { ...n, x: cx + Math.cos(angle) * rx, y: cy + Math.sin(angle) * ry };
  });

  return (
    <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height: 390, display: 'block', background: 'var(--bg-inset)', borderRadius: 'var(--r-md)', border: '1px solid var(--border)' }}>
      {edges.map((e, i) => {
        const s = placed[e.source];
        const t = placed[e.target];
        if (!s || !t) return null;
        return (
          <line
            key={i}
            x1={s.x} y1={s.y} x2={t.x} y2={t.y}
            stroke={e.label === 'prerequisite' ? 'var(--accent)' : 'var(--border-strong)'}
            strokeOpacity={e.label === 'prerequisite' ? 0.55 : 0.45}
            strokeWidth={e.label === 'prerequisite' ? 1.4 : 1}
            strokeDasharray={e.label === 'prerequisite' ? '4 3' : undefined}
          />
        );
      })}
      {Object.values(placed).map((n) => {
        const fill = n.kind === 'subject' ? '#1D2026' : n.is_weak ? '#2B1F20' : (n.mastery || 0) >= 75 ? '#1B2A23' : '#17191E';
        const stroke = n.kind === 'subject' ? 'var(--accent)' : n.is_weak ? 'var(--error)' : (n.mastery || 0) >= 75 ? 'var(--success)' : 'var(--border-strong)';
        return (
          <g key={n.id}>
            <circle cx={n.x} cy={n.y} r={n.kind === 'subject' ? 20 : 14} fill={fill} stroke={stroke} strokeWidth="1.5" />
            <text x={n.x} y={n.y + 3.5} textAnchor="middle" fill="var(--text-primary)" fontSize="9.5" fontWeight="600">
              {Math.round(n.mastery || 0)}%
            </text>
            <text x={n.x} y={n.y + (n.kind === 'subject' ? 33 : 27)} textAnchor="middle" fill="var(--text-secondary)" fontSize="10.5">
              {n.label.length > 20 ? `${n.label.slice(0, 19)}…` : n.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export function KnowledgeMapPage() {
  const [tab, setTab] = useState('graph');
  const [graph, setGraph] = useState({ nodes: [], edges: [] });
  const [wbTopic, setWbTopic] = useState('TCP 3-Way Handshake');
  const [wbData, setWbData] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api.knowledgeGraph().then(setGraph).catch((err) => setError(extractError(err)));
  }, []);

  const buildDiagram = async (e) => {
    e.preventDefault();
    try { setWbData(await api.generateWhiteboard(wbTopic, 'flowchart')); }
    catch (err) { setError(extractError(err)); }
  };

  return (
    <div>
      <PageHeader
        title="Knowledge Map"
        subtitle="Concept dependency graph and structured whiteboard flowchart generator."
      />
      <ErrorBanner message={error} />

      <div style={{ marginBottom: 16 }}>
        <Tabs
          value={tab}
          onChange={setTab}
          items={[
            { id: 'graph', label: 'Dependency Graph', icon: GitBranch, count: graph.nodes.length },
            { id: 'whiteboard', label: 'Concept Whiteboard', icon: PenTool },
          ]}
        />
      </div>

      {tab === 'graph' && (
        <Panel
          title="Curriculum graph"
          actions={
            <div className="row" style={{ gap: 6 }}>
              <Badge variant="error">Weak</Badge>
              <Badge>In progress</Badge>
              <Badge variant="success">Mastered</Badge>
            </div>
          }
          padded
        >
          <ConceptGraph graph={graph} />
        </Panel>
      )}

      {tab === 'whiteboard' && (
        <Panel title="Generate concept flowchart" padded>
          <form onSubmit={buildDiagram} style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
            <input className="input" value={wbTopic} onChange={(e) => setWbTopic(e.target.value)} placeholder="Enter concept..." />
            <button type="submit" className="btn btn-primary">Generate</button>
          </form>
          {wbData && (
            <div className="grid-2">
              <svg viewBox="0 0 600 400" style={{ width: '100%', height: 320, background: 'var(--bg-inset)', borderRadius: 'var(--r-md)', border: '1px solid var(--border)' }}>
                {wbData.edges.map((e, i) => {
                  const s = wbData.nodes.find((n) => n.id === e.from);
                  const t = wbData.nodes.find((n) => n.id === e.to);
                  if (!s || !t) return null;
                  return <line key={i} x1={s.x} y1={s.y} x2={t.x} y2={t.y} stroke="var(--border-strong)" strokeWidth="1.4" />;
                })}
                {wbData.nodes.map((n) => (
                  <g key={n.id}>
                    <rect x={n.x - 84} y={n.y - 20} width="168" height="40" rx="6" fill="var(--bg-surface)" stroke={n.kind === 'root' ? 'var(--accent)' : n.kind === 'warning' ? 'var(--warning)' : n.kind === 'goal' ? 'var(--success)' : 'var(--border-strong)'} />
                    <text x={n.x} y={n.y + 4} textAnchor="middle" fill="var(--text-primary)" fontSize="11" fontWeight="500">{n.label.slice(0, 22)}</text>
                  </g>
                ))}
              </svg>
              <CodeBlock code={wbData.mermaid} language="mermaid" />
            </div>
          )}
        </Panel>
      )}
    </div>
  );
}
