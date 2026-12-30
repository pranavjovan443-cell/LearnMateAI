import React, { useEffect, useRef, useState } from 'react';
import {
  Play, CheckSquare, Bug, Sparkles, Save, Trash2, FileCode2,
  FolderCode, Settings2, Terminal, X,
} from 'lucide-react';
import { api, extractError } from '../services/api';
import { HighlightedCode } from '../components/ui/CodeBlock';
import { Badge } from '../components/ui/Primitives';
import { useToast } from '../components/ui/Toast';

const STARTERS = {
  python: "def solve(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []\n\nprint(solve([2, 7, 11, 15], 9))\n",
  javascript: "function twoSum(nums, target) {\n  const map = new Map();\n  for (let i = 0; i < nums.length; i++) {\n    const diff = target - nums[i];\n    if (map.has(diff)) return [map.get(diff), i];\n    map.set(nums[i], i);\n  }\n  return [];\n}\nconsole.log(JSON.stringify(twoSum([2, 7, 11, 15], 9)));\n",
  c: "#include <stdio.h>\nint main() {\n    int a = 5, b = 7;\n    printf(\"%d\\n\", a + b);\n    return 0;\n}\n",
  cpp: "#include <iostream>\n#include <vector>\nusing namespace std;\nint main() {\n    vector<int> v = {2, 7, 11, 15};\n    cout << v[0] + v[1] << endl;\n    return 0;\n}\n",
  java: "public class Main {\n    public static void main(String[] args) {\n        System.out.println(\"Ready\");\n    }\n}\n",
  sql: "SELECT name, major, gpa\nFROM students\nWHERE gpa >= 3.5\nORDER BY gpa DESC;\n",
};

const EXT = { python: 'py', javascript: 'js', c: 'c', cpp: 'cpp', java: 'java', sql: 'sql' };

export function CodingLabPage() {
  const toast = useToast();
  const [problems, setProblems] = useState([]);
  const [projects, setProjects] = useState([]);
  const [tabs, setTabs] = useState([{ id: 'scratch', name: 'main.py', language: 'python', code: STARTERS.python, stdin: '', problemId: null }]);
  const [activeTabId, setActiveTabId] = useState('scratch');

  const [terminalTab, setTerminalTab] = useState('output'); // output | input | tests
  const [output, setOutput] = useState(null);
  const [subResult, setSubResult] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [fontSize, setFontSize] = useState(13);
  const [showSettings, setShowSettings] = useState(false);
  const [projectName, setProjectName] = useState('');
  const [busy, setBusy] = useState('');

  const preRef = useRef(null);
  const areaRef = useRef(null);

  const loadAll = async () => {
    try {
      const [p, pr] = await Promise.all([api.listProblems(), api.listProjects()]);
      setProblems(p);
      setProjects(pr);
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  useEffect(() => { loadAll(); }, []);

  const currentTab = tabs.find((t) => t.id === activeTabId) || tabs[0];
  const currentProblem = currentTab?.problemId ? problems.find((p) => p.id === currentTab.problemId) : null;

  const updateCurrentTab = (patch) => {
    setTabs((prev) => prev.map((t) => (t.id === currentTab.id ? { ...t, ...patch } : t)));
  };

  const openProblem = (p) => {
    const id = `prob-${p.id}`;
    if (!tabs.find((t) => t.id === id)) {
      const lang = p.language || 'python';
      setTabs((prev) => [...prev, {
        id,
        name: `${p.title.toLowerCase().replace(/[^a-z0-9]+/g, '_')}.${EXT[lang] || 'txt'}`,
        language: lang,
        code: p.starter_code || STARTERS[lang] || STARTERS.python,
        stdin: p.sample_input || '',
        problemId: p.id,
      }]);
    }
    setActiveTabId(id);
    setSubResult(null);
    setOutput(null);
  };

  const openProject = (pr) => {
    const id = `proj-${pr.id}`;
    if (!tabs.find((t) => t.id === id)) {
      setTabs((prev) => [...prev, {
        id,
        name: `${pr.title.replace(/\s+/g, '_')}.${EXT[pr.language] || 'txt'}`,
        language: pr.language,
        code: pr.code,
        stdin: pr.stdin_sample || '',
        problemId: null,
      }]);
    }
    setActiveTabId(id);
  };

  const closeTab = (id, e) => {
    e.stopPropagation();
    if (tabs.length === 1) return;
    const next = tabs.filter((t) => t.id !== id);
    setTabs(next);
    if (activeTabId === id) setActiveTabId(next[next.length - 1].id);
  };

  const handleRun = async () => {
    setBusy('run');
    setTerminalTab('output');
    try {
      const res = await api.executeCode({ code: currentTab.code, language: currentTab.language, stdin: currentTab.stdin });
      setOutput(res);
      setAnalysis(res.complexity);
    } catch (err) {
      toast.push(extractError(err), 'error');
    } finally {
      setBusy('');
    }
  };

  const handleSubmit = async () => {
    if (!currentTab.problemId) {
      toast.push('Select a problem from the explorer to submit and grade.', 'info');
      return;
    }
    setBusy('submit');
    setTerminalTab('tests');
    try {
      const res = await api.submitCode({ problem_id: currentTab.problemId, code: currentTab.code, language: currentTab.language });
      setSubResult(res);
      setOutput({ success: res.status === 'Passed', stdout: res.stdout, stderr: res.stderr, runtime_ms: res.runtime_ms, sandbox_mode: 'isolated' });
      toast.push(`Submission: ${res.status}`, res.status === 'Passed' ? 'success' : 'error');
    } catch (err) {
      toast.push(extractError(err), 'error');
    } finally {
      setBusy('');
    }
  };

  const handleAnalyze = async (action) => {
    setBusy(action);
    try {
      const res = await api.analyzeCode({ code: currentTab.code, language: currentTab.language, action });
      setAnalysis({ ...(res.analysis || {}), summary: res.summary, action, generated_test_cases: res.generated_test_cases });
    } catch (err) {
      toast.push(extractError(err), 'error');
    } finally {
      setBusy('');
    }
  };

  const handleSaveProject = async (e) => {
    e.preventDefault();
    if (!projectName.trim()) return;
    try {
      await api.createProject({ title: projectName.trim(), language: currentTab.language, code: currentTab.code, stdin_sample: currentTab.stdin });
      setProjectName('');
      setProjects(await api.listProjects());
      toast.push('Project saved.', 'success');
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const deleteProject = async (id, e) => {
    e.stopPropagation();
    try {
      await api.deleteProject(id);
      setProjects((prev) => prev.filter((p) => p.id !== id));
    } catch (err) {
      toast.push(extractError(err), 'error');
    }
  };

  const syncScroll = () => {
    if (preRef.current && areaRef.current) {
      preRef.current.scrollTop = areaRef.current.scrollTop;
      preRef.current.scrollLeft = areaRef.current.scrollLeft;
    }
  };

  const handleEditorKey = (e) => {
    if (e.key === 'Tab') {
      e.preventDefault();
      const { selectionStart, selectionEnd, value } = e.target;
      const next = `${value.slice(0, selectionStart)}    ${value.slice(selectionEnd)}`;
      updateCurrentTab({ code: next });
      requestAnimationFrame(() => {
        if (areaRef.current) areaRef.current.selectionStart = areaRef.current.selectionEnd = selectionStart + 4;
      });
    } else if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault();
      handleRun();
    }
  };

  const lines = (currentTab?.code || '').split('\n');

  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: '232px minmax(0, 1fr) 292px',
      height: 'calc(100vh - var(--topbar-h))',
      minHeight: 560,
      background: 'var(--bg-primary)',
    }}>
      {/* LEFT: Explorer & Saved Projects */}
      <aside style={{ borderRight: '1px solid var(--border)', background: 'var(--bg-secondary)', display: 'flex', flexDirection: 'column', minHeight: 0 }}>
        <div style={{ padding: 10, borderBottom: '1px solid var(--border)' }}>
          <label className="field-label" style={{ marginBottom: 4 }}>Language</label>
          <select
            className="select"
            style={{ height: 30, fontSize: 12 }}
            value={currentTab.language}
            onChange={(e) => {
              const lang = e.target.value;
              updateCurrentTab({
                language: lang,
                name: currentTab.name.replace(/\.[^.]+$/, '') + `.${EXT[lang]}`,
                code: currentTab.problemId ? currentTab.code : STARTERS[lang],
              });
            }}
          >
            {Object.keys(STARTERS).map((l) => <option key={l} value={l}>{l.toUpperCase()}</option>)}
          </select>
        </div>

        <div style={{ flex: 1, overflowY: 'auto', padding: 8 }}>
          <div className="sidebar-group-label" style={{ paddingLeft: 4 }}>Problems</div>
          {problems.map((p) => (
            <button
              key={p.id}
              type="button"
              className={`sidebar-link ${currentTab.problemId === p.id ? 'active' : ''}`}
              style={{ padding: '5px 8px', justifyContent: 'space-between', fontSize: 12 }}
              onClick={() => openProblem(p)}
            >
              <span className="row truncate" style={{ gap: 6 }}>
                <FileCode2 size={13} style={{ flexShrink: 0 }} />
                <span className="truncate">{p.title}</span>
              </span>
              <span style={{ fontSize: 10, color: p.difficulty === 'Easy' ? 'var(--success)' : p.difficulty === 'Hard' ? 'var(--error)' : 'var(--warning)' }}>
                {p.difficulty[0]}
              </span>
            </button>
          ))}

          <div className="sidebar-group-label" style={{ paddingLeft: 4, marginTop: 14 }}>Saved Projects</div>
          <form onSubmit={handleSaveProject} style={{ display: 'flex', gap: 4, marginBottom: 6 }}>
            <input className="input" style={{ height: 28, fontSize: 12 }} value={projectName} onChange={(e) => setProjectName(e.target.value)} placeholder="Save current as..." />
            <button type="submit" className="btn btn-secondary btn-icon btn-sm" title="Save project"><Save size={12} /></button>
          </form>
          {projects.length === 0 ? (
            <div style={{ fontSize: 11.5, color: 'var(--text-tertiary)', padding: '4px 6px' }}>No saved files.</div>
          ) : projects.map((pr) => (
            <div
              key={pr.id}
              onClick={() => openProject(pr)}
              style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '5px 6px', borderRadius: 'var(--r-sm)', cursor: 'pointer', fontSize: 12, color: 'var(--text-secondary)' }}
            >
              <span className="row truncate" style={{ gap: 6 }}>
                <FolderCode size={13} />
                <span className="truncate">{pr.title}</span>
              </span>
              <button type="button" onClick={(e) => deleteProject(pr.id, e)} style={{ background: 'none', border: 'none', color: 'var(--text-tertiary)', cursor: 'pointer' }}>
                <Trash2 size={11} />
              </button>
            </div>
          ))}
        </div>
      </aside>

      {/* CENTER: Editor + Bottom Terminal */}
      <div style={{ display: 'flex', flexDirection: 'column', minWidth: 0, minHeight: 0 }}>
        {/* Tab bar */}
        <div style={{
          height: 38, borderBottom: '1px solid var(--border)', background: 'var(--bg-secondary)',
          display: 'flex', alignItems: 'center', justifyContent: 'space-between', paddingRight: 8, flexShrink: 0,
        }}>
          <div style={{ display: 'flex', height: '100%', overflowX: 'auto' }}>
            {tabs.map((t) => {
              const active = t.id === currentTab.id;
              return (
                <div
                  key={t.id}
                  onClick={() => setActiveTabId(t.id)}
                  style={{
                    display: 'flex', alignItems: 'center', gap: 6, padding: '0 12px', height: '100%',
                    fontSize: 12, cursor: 'pointer', borderRight: '1px solid var(--border)',
                    background: active ? 'var(--code-bg)' : 'transparent',
                    color: active ? 'var(--text-primary)' : 'var(--text-secondary)',
                    borderTop: active ? '2px solid var(--accent)' : '2px solid transparent',
                    whiteSpace: 'nowrap',
                  }}
                >
                  <span className="mono">{t.name}</span>
                  {tabs.length > 1 && (
                    <button type="button" onClick={(e) => closeTab(t.id, e)} style={{ background: 'none', border: 'none', color: 'var(--text-tertiary)', cursor: 'pointer', display: 'flex' }}>
                      <X size={11} />
                    </button>
                  )}
                </div>
              );
            })}
          </div>
          <div className="row" style={{ gap: 6 }}>
            <button type="button" className="btn btn-ghost btn-icon btn-sm" onClick={() => setShowSettings((v) => !v)} title="Editor settings">
              <Settings2 size={13} />
            </button>
            <button type="button" className="btn btn-secondary btn-sm" onClick={handleRun} disabled={!!busy}>
              <Play size={12} /> {busy === 'run' ? 'Running' : 'Run'}
            </button>
            <button type="button" className="btn btn-primary btn-sm" onClick={handleSubmit} disabled={!!busy || !currentTab.problemId}>
              <CheckSquare size={12} /> Submit
            </button>
          </div>
        </div>

        {showSettings && (
          <div style={{ padding: '6px 12px', borderBottom: '1px solid var(--border)', background: 'var(--bg-surface)', display: 'flex', alignItems: 'center', gap: 14, fontSize: 12 }}>
            <span style={{ color: 'var(--text-secondary)' }}>Font size:</span>
            {[12, 13, 14, 15].map((sz) => (
              <button key={sz} type="button" className={`btn btn-sm ${fontSize === sz ? 'btn-secondary' : 'btn-ghost'}`} style={{ height: 22, padding: '0 8px' }} onClick={() => setFontSize(sz)}>
                {sz}px
              </button>
            ))}
            <span style={{ color: 'var(--text-tertiary)', marginLeft: 'auto' }}>Shortcut: Ctrl+Enter to run</span>
          </div>
        )}

        {/* Code Editor Surface */}
        <div style={{ flex: 1, minHeight: 220, background: 'var(--code-bg)', display: 'flex', position: 'relative', overflow: 'hidden' }}>
          <div
            className="mono tabular"
            style={{
              width: 46, padding: '12px 10px', textAlign: 'right', userSelect: 'none',
              color: '#525866', borderRight: '1px solid rgba(255,255,255,0.06)',
              fontSize, lineHeight: 1.55, overflow: 'hidden', flexShrink: 0,
            }}
          >
            {lines.map((_, i) => <div key={i}>{i + 1}</div>)}
          </div>
          <div style={{ position: 'relative', flex: 1, minWidth: 0 }}>
            <pre
              ref={preRef}
              aria-hidden="true"
              className="mono"
              style={{
                position: 'absolute', inset: 0, margin: 0, padding: 12,
                fontSize, lineHeight: 1.55, whiteSpace: 'pre', overflow: 'hidden', pointerEvents: 'none',
              }}
            >
              <HighlightedCode code={currentTab.code} />
            </pre>
            <textarea
              ref={areaRef}
              value={currentTab.code}
              onChange={(e) => updateCurrentTab({ code: e.target.value })}
              onScroll={syncScroll}
              onKeyDown={handleEditorKey}
              spellCheck={false}
              autoCapitalize="off"
              autoComplete="off"
              className="mono"
              style={{
                position: 'absolute', inset: 0, width: '100%', height: '100%',
                margin: 0, padding: 12, border: 'none', outline: 'none', resize: 'none',
                background: 'transparent', color: 'transparent', caretColor: '#F4F4F5',
                fontSize, lineHeight: 1.55, whiteSpace: 'pre', overflow: 'auto',
              }}
            />
          </div>
        </div>

        {/* Bottom Terminal */}
        <div style={{ height: 196, borderTop: '1px solid var(--border)', background: 'var(--bg-secondary)', display: 'flex', flexDirection: 'column', flexShrink: 0 }}>
          <div style={{ height: 34, borderBottom: '1px solid var(--border)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 10px' }}>
            <div className="row" style={{ gap: 2 }}>
              {[['output', 'Output'], ['input', 'Input'], ['tests', 'Test Results']].map(([id, label]) => (
                <button
                  key={id}
                  type="button"
                  className={`tab-btn ${terminalTab === id ? 'active' : ''}`}
                  style={{ padding: '6px 10px', fontSize: 12 }}
                  onClick={() => setTerminalTab(id)}
                >
                  {label}
                </button>
              ))}
            </div>
            {output && (
              <Badge variant={output.success ? 'success' : 'error'}>
                <Terminal size={10} /> {output.runtime_ms}ms · {output.sandbox_mode}
              </Badge>
            )}
          </div>

          <div style={{ flex: 1, overflowY: 'auto', padding: 10 }}>
            {terminalTab === 'output' && (
              !output ? (
                <div style={{ fontSize: 12, color: 'var(--text-tertiary)' }}>Run your code to view stdout and stderr from the isolated sandbox.</div>
              ) : (
                <pre className="mono" style={{ margin: 0, fontSize: 12, color: output.stderr ? 'var(--error)' : 'var(--text-primary)', whiteSpace: 'pre-wrap' }}>
                  {output.stdout || ''}{output.stderr ? `\n${output.stderr}` : ''}{!output.stdout && !output.stderr ? '(no output)' : ''}
                </pre>
              )
            )}

            {terminalTab === 'input' && (
              <textarea
                className="textarea mono"
                style={{ height: '100%', minHeight: 110, fontSize: 12 }}
                value={currentTab.stdin}
                onChange={(e) => updateCurrentTab({ stdin: e.target.value })}
                placeholder="Standard input passed to your program..."
              />
            )}

            {terminalTab === 'tests' && (
              !subResult ? (
                <div style={{ fontSize: 12, color: 'var(--text-tertiary)' }}>Submit a practice problem to inspect test-case results.</div>
              ) : (
                <div className="stack" style={{ gap: 6 }}>
                  <div style={{ fontSize: 12.5, fontWeight: 500, color: subResult.status === 'Passed' ? 'var(--success)' : 'var(--error)' }}>
                    Status: {subResult.status} · Time {subResult.time_complexity} · Space {subResult.space_complexity}
                  </div>
                  {(subResult.test_results || []).map((tc) => (
                    <div key={tc.case} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, padding: '5px 8px', background: 'var(--bg-inset)', border: '1px solid var(--border)', borderRadius: 'var(--r-sm)' }}>
                      <span className="mono">Case #{tc.case}: expected {tc.expected}, got {tc.actual}</span>
                      <Badge variant={tc.passed ? 'success' : 'error'}>{tc.passed ? 'PASS' : 'FAIL'}</Badge>
                    </div>
                  ))}
                </div>
              )
            )}
          </div>
        </div>
      </div>

      {/* RIGHT: Problem Spec & AI Coding Assistant */}
      <aside style={{ borderLeft: '1px solid var(--border)', background: 'var(--bg-secondary)', display: 'flex', flexDirection: 'column', minHeight: 0, overflowY: 'auto' }}>
        <div className="panel-header" style={{ padding: '10px 12px' }}>
          <span className="panel-title">Assistant</span>
          <Badge>Static + Sandbox</Badge>
        </div>

        <div style={{ padding: 12, display: 'flex', flexDirection: 'column', gap: 12 }}>
          {currentProblem && (
            <div style={{ paddingBottom: 12, borderBottom: '1px solid var(--border)' }}>
              <div className="row-between" style={{ marginBottom: 6 }}>
                <span style={{ fontSize: 13, fontWeight: 600 }}>{currentProblem.title}</span>
                <Badge variant={currentProblem.difficulty === 'Easy' ? 'success' : 'warning'}>{currentProblem.difficulty}</Badge>
              </div>
              <p style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.5 }}>{currentProblem.statement}</p>
            </div>
          )}

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6 }}>
            {[
              ['debug', Bug, 'Debug'],
              ['explain', Sparkles, 'Explain'],
              ['optimize', Sparkles, 'Optimize'],
              ['test_cases', CheckSquare, 'Test cases'],
            ].map(([act, Icon, label]) => (
              <button key={act} type="button" className="btn btn-secondary btn-sm" onClick={() => handleAnalyze(act)} disabled={!!busy}>
                <Icon size={12} /> {label}
              </button>
            ))}
          </div>

          {analysis && (
            <div style={{ borderTop: '1px solid var(--border)', paddingTop: 12, display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div className="row" style={{ gap: 6, flexWrap: 'wrap' }}>
                <Badge variant="accent">Time {analysis.time_complexity}</Badge>
                <Badge>Space {analysis.space_complexity}</Badge>
              </div>
              {analysis.summary && <p style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{analysis.summary}</p>}
              {(analysis.optimizations || []).length > 0 && (
                <div>
                  <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-tertiary)', textTransform: 'uppercase', marginBottom: 5 }}>Notes</div>
                  {analysis.optimizations.map((o, i) => (
                    <div key={i} style={{ fontSize: 12, color: 'var(--text-secondary)', padding: '6px 8px', background: 'var(--bg-inset)', border: '1px solid var(--border)', borderRadius: 'var(--r-sm)', marginBottom: 5 }}>
                      {o}
                    </div>
                  ))}
                </div>
              )}
              {analysis.generated_test_cases?.length > 0 && (
                <div>
                  <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-tertiary)', textTransform: 'uppercase', marginBottom: 5 }}>Edge Cases</div>
                  {analysis.generated_test_cases.map((tc, i) => (
                    <div key={i} style={{ fontSize: 11.5, color: 'var(--text-secondary)', padding: '4px 0', borderBottom: '1px solid var(--border)' }}>
                      <strong style={{ color: 'var(--text-primary)' }}>{tc.name}:</strong> {tc.purpose}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {!analysis && !currentProblem && (
            <div style={{ fontSize: 12, color: 'var(--text-tertiary)', lineHeight: 1.5 }}>
              Use the toolbar above to run, debug, analyze complexity, optimize, or generate edge-case tests.
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}
