import axios from 'axios';

export const API_ORIGIN =
  import.meta.env.VITE_API_ORIGIN !== undefined
    ? import.meta.env.VITE_API_ORIGIN
    : 'http://localhost:8000';
export const API_BASE_URL = `${API_ORIGIN}/api/v1`;
const _wsOrigin = API_ORIGIN || (typeof window !== 'undefined' ? window.location.origin : 'http://localhost:8000');
export const WS_TUTOR_URL = `${_wsOrigin.replace(/^http/, 'ws')}/api/v1/ws/tutor`;

const client = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 25000,
});

export const tokenStore = {
  getAccess: () => localStorage.getItem('lm_access_token'),
  getRefresh: () => localStorage.getItem('lm_refresh_token'),
  setTokens: (access, refresh) => {
    if (access) localStorage.setItem('lm_access_token', access);
    if (refresh) localStorage.setItem('lm_refresh_token', refresh);
  },
  clear: () => {
    localStorage.removeItem('lm_access_token');
    localStorage.removeItem('lm_refresh_token');
  },
};

client.interceptors.request.use((config) => {
  const token = tokenStore.getAccess();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshPromise = null;
client.interceptors.response.use(
  (res) => res,
  async (err) => {
    const original = err.config;
    const isAuthRoute = original?.url?.includes('/auth/login') || original?.url?.includes('/auth/refresh');
    if (err.response?.status === 401 && !original?._retry && !isAuthRoute) {
      const refresh = tokenStore.getRefresh();
      if (refresh) {
        original._retry = true;
        try {
          if (!refreshPromise) {
            refreshPromise = axios
              .post(`${API_BASE_URL}/auth/refresh`, { refresh_token: refresh })
              .then((r) => {
                tokenStore.setTokens(r.data.access_token, r.data.refresh_token);
                return r.data.access_token;
              })
              .finally(() => {
                refreshPromise = null;
              });
          }
          const newAccess = await refreshPromise;
          original.headers.Authorization = `Bearer ${newAccess}`;
          return client(original);
        } catch {
          tokenStore.clear();
        }
      }
    }
    return Promise.reject(err);
  }
);

export function extractError(err) {
  return err?.response?.data?.detail || err?.message || 'Request failed. Please ensure the backend server is running.';
}

export const api = {
  // Health
  health: () => axios.get(`${API_ORIGIN}/health`).then((r) => r.data),

  // Auth & Sessions
  register: async (payload) => {
    const { data } = await client.post('/auth/register', payload);
    tokenStore.setTokens(data.access_token, data.refresh_token);
    return data;
  },
  login: async (payload) => {
    const { data } = await client.post('/auth/login', payload);
    tokenStore.setTokens(data.access_token, data.refresh_token);
    return data;
  },
  logout: async () => {
    try {
      await client.post('/auth/logout', { refresh_token: tokenStore.getRefresh() || '' });
    } finally {
      tokenStore.clear();
    }
  },
  forgotPassword: (email) => client.post('/auth/forgot-password', { email }).then((r) => r.data),
  resetPassword: (reset_token, new_password) =>
    client.post('/auth/reset-password', { reset_token, new_password }).then((r) => r.data),
  me: () => client.get('/auth/me').then((r) => r.data),
  updateProfile: (payload) => client.put('/auth/profile', payload).then((r) => r.data),
  updatePreferences: (payload) => client.put('/auth/preferences', payload).then((r) => r.data),
  completeOnboarding: (payload) => client.post('/auth/onboarding', payload).then((r) => r.data),
  listSessions: () => client.get('/auth/sessions').then((r) => r.data),
  revokeSession: (id) => client.delete(`/auth/sessions/${id}`).then((r) => r.data),

  // Dashboard
  dashboardOverview: () => client.get('/dashboard/overview').then((r) => r.data),

  // Chat & Multi-Agent
  chatMeta: () => client.get('/chat/meta').then((r) => r.data),
  listConversations: (q = '') => client.get('/chat/conversations', { params: q ? { q } : {} }).then((r) => r.data),
  getConversation: (id) => client.get(`/chat/conversations/${id}`).then((r) => r.data),
  renameConversation: (id, title) => client.patch(`/chat/conversations/${id}`, { title }).then((r) => r.data),
  deleteConversation: (id) => client.delete(`/chat/conversations/${id}`).then((r) => r.data),
  sendChat: (payload) => client.post('/chat/query', payload).then((r) => r.data),

  // Subjects, Topics & Roadmap
  listSubjects: () => client.get('/subjects/').then((r) => r.data),
  createSubject: (payload) => client.post('/subjects/', payload).then((r) => r.data),
  deleteSubject: (id) => client.delete(`/subjects/${id}`).then((r) => r.data),
  addTopic: (subjectId, payload) => client.post(`/subjects/${subjectId}/topics`, payload).then((r) => r.data),
  seedSubjects: () => client.post('/subjects/seed_defaults').then((r) => r.data),

  // Intelligence & Advanced Features
  getMastery: () => client.get('/intelligence/mastery').then((r) => r.data),
  getLearningDna: () => client.get('/intelligence/learning-dna').then((r) => r.data),
  listAssessments: () => client.get('/intelligence/assessments').then((r) => r.data),
  listGoals: () => client.get('/intelligence/goals').then((r) => r.data),
  createGoal: (payload) => client.post('/intelligence/goals', payload).then((r) => r.data),
  toggleGoal: (id) => client.patch(`/intelligence/goals/${id}/toggle`).then((r) => r.data),
  listMemories: () => client.get('/intelligence/memories').then((r) => r.data),
  addMemory: (payload) => client.post('/intelligence/memories', payload).then((r) => r.data),
  deleteMemory: (id) => client.delete(`/intelligence/memories/${id}`).then((r) => r.data),
  knowledgeGraph: () => client.get('/intelligence/knowledge-graph').then((r) => r.data),
  recommendations: () => client.get('/intelligence/recommendations').then((r) => r.data),
  generateWhiteboard: (topic, style = 'flowchart') =>
    client.post('/intelligence/whiteboard', { topic, style }).then((r) => r.data),
  generatePodcast: (title, notes) =>
    client.post('/intelligence/podcast', { title, notes }).then((r) => r.data),
  logFocusSession: (minutes, topic = 'Deep Focus') =>
    client.post('/intelligence/focus-session', { minutes, topic }).then((r) => r.data),
  runResearch: (query) => client.post('/intelligence/research', { query }).then((r) => r.data),

  // Coding Lab
  listProblems: () => client.get('/coding/problems').then((r) => r.data),
  executeCode: (payload) => client.post('/coding/execute', payload).then((r) => r.data),
  analyzeCode: (payload) => client.post('/coding/analyze', payload).then((r) => r.data),
  submitCode: (payload) => client.post('/coding/submit', payload).then((r) => r.data),
  listSubmissions: () => client.get('/coding/submissions').then((r) => r.data),
  listProjects: () => client.get('/coding/projects').then((r) => r.data),
  createProject: (payload) => client.post('/coding/projects', payload).then((r) => r.data),
  deleteProject: (id) => client.delete(`/coding/projects/${id}`).then((r) => r.data),

  // Quizzes
  listQuizzes: () => client.get('/quizzes/').then((r) => r.data),
  quizHistory: () => client.get('/quizzes/history').then((r) => r.data),
  generateQuiz: (payload) => client.post('/quizzes/generate', payload).then((r) => r.data),
  submitQuiz: (quizId, payload) => client.post(`/quizzes/${quizId}/submit`, payload).then((r) => r.data),
  retestQuiz: (quizId) => client.post(`/quizzes/${quizId}/retest`).then((r) => r.data),

  // Flashcards (SM-2)
  listFlashcards: (dueOnly = false) =>
    client.get('/flashcards/', { params: { due_only: dueOnly } }).then((r) => r.data),
  generateFlashcards: (payload) => client.post('/flashcards/generate', payload).then((r) => r.data),
  createFlashcard: (payload) => client.post('/flashcards/', payload).then((r) => r.data),
  reviewFlashcard: (id, rating) => client.post(`/flashcards/${id}/review`, { rating }).then((r) => r.data),
  toggleFlashcardBookmark: (id) => client.patch(`/flashcards/${id}/bookmark`).then((r) => r.data),
  deleteFlashcard: (id) => client.delete(`/flashcards/${id}`).then((r) => r.data),

  // Documents & RAG
  listDocuments: () => client.get('/documents/').then((r) => r.data),
  uploadDocument: (formData) =>
    client.post('/documents/upload', formData, { headers: { 'Content-Type': 'multipart/form-data' } }).then((r) => r.data),
  askDocument: (docId, question) => client.post(`/documents/${docId}/ask`, { question }).then((r) => r.data),
  deleteDocument: (docId) => client.delete(`/documents/${docId}`).then((r) => r.data),

  // Study Planner
  listPlans: () => client.get('/study-plans/').then((r) => r.data),
  generatePlan: (payload) => client.post('/study-plans/generate', payload).then((r) => r.data),
  listSchedules: () => client.get('/study-plans/schedules').then((r) => r.data),
  generateSchedule: (payload) => client.post('/study-plans/schedules/generate', payload).then((r) => r.data),
  listTasks: () => client.get('/study-plans/tasks').then((r) => r.data),
  createTask: (payload) => client.post('/study-plans/tasks', payload).then((r) => r.data),
  toggleTask: (id) => client.patch(`/study-plans/tasks/${id}/toggle`).then((r) => r.data),
  deleteTask: (id) => client.delete(`/study-plans/tasks/${id}`).then((r) => r.data),
  autoReschedule: () => client.post('/study-plans/tasks/auto-reschedule').then((r) => r.data),

  // Placement Prep
  placementOverview: () => client.get('/placement/overview').then((r) => r.data),
  trackQuestions: (trackId) => client.get(`/placement/tracks/${trackId}/questions`).then((r) => r.data),
  startInterview: (payload) => client.post('/placement/interviews/start', payload).then((r) => r.data),
  getInterview: (id) => client.get(`/placement/interviews/${id}`).then((r) => r.data),
  answerInterview: (id, answer) => client.post(`/placement/interviews/${id}/answer`, { answer }).then((r) => r.data),

  // Bookmarks & Search
  listBookmarks: () => client.get('/bookmarks/').then((r) => r.data),
  addBookmark: (payload) => client.post('/bookmarks/', payload).then((r) => r.data),
  search: (q) => client.get('/search/', { params: { q } }).then((r) => r.data),

  // Admin
  adminOverview: () => client.get('/admin/overview').then((r) => r.data),
  adminUsers: () => client.get('/admin/users').then((r) => r.data),
  adminUpdateUser: (id, payload) => client.patch(`/admin/users/${id}`, payload).then((r) => r.data),
  adminAuditLogs: () => client.get('/admin/audit-logs').then((r) => r.data),
};
