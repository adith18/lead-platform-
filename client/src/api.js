const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

function getTokens() {
  return {
    access: localStorage.getItem('access'),
    refresh: localStorage.getItem('refresh'),
  };
}

function setTokens({ access, refresh }) {
  if (access) localStorage.setItem('access', access);
  if (refresh) localStorage.setItem('refresh', refresh);
}

function clearTokens() {
  localStorage.removeItem('access');
  localStorage.removeItem('refresh');
  localStorage.removeItem('user');
}

async function refreshAccessToken() {
  const { refresh } = getTokens();
  if (!refresh) return null;
  const resp = await fetch(`${API_URL}/auth/refresh/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh }),
  });
  if (!resp.ok) return null;
  const data = await resp.json();
  setTokens({ access: data.access });
  return data.access;
}

// Core request helper: attaches the bearer token, retries once on 401 via refresh,
// and always surfaces the server's {error: "..."} message on failure.
async function request(path, { method = 'GET', body, auth = true, params } = {}) {
  let url = `${API_URL}${path}`;
  if (params) {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== '')
    ).toString();
    if (qs) url += `?${qs}`;
  }

  const doFetch = async (token) => {
    const headers = { 'Content-Type': 'application/json' };
    if (auth && token) headers.Authorization = `Bearer ${token}`;
    return fetch(url, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  };

  let { access } = getTokens();
  let resp = await doFetch(access);

  if (resp.status === 401 && auth) {
    const newAccess = await refreshAccessToken();
    if (newAccess) {
      resp = await doFetch(newAccess);
    } else {
      clearTokens();
      window.location.href = '/login';
      throw new Error('Session expired');
    }
  }

  const isJson = resp.headers.get('content-type')?.includes('application/json');
  const data = isJson ? await resp.json() : null;

  if (!resp.ok) {
    const message = data?.error ? JSON.stringify(data.error) : `Request failed (${resp.status})`;
    const err = new Error(message);
    err.status = resp.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  login: (username, password) =>
    request('/auth/login/', { method: 'POST', body: { username, password }, auth: false }),
  me: () => request('/me/'),
  users: () => request('/users/'),
  submitPublicLead: (payload) =>
    request('/public/leads/', { method: 'POST', body: payload, auth: false }),
  listLeads: (params) => request('/leads/', { params }),
  getLead: (id) => request(`/leads/${id}/`),
  updateLead: (id, payload) => request(`/leads/${id}/`, { method: 'PATCH', body: payload }),
  deleteLead: (id) => request(`/leads/${id}/`, { method: 'DELETE' }),
  createLead: (payload) => request('/leads/', { method: 'POST', body: payload }),
  addNote: (id, body) => request(`/leads/${id}/notes/`, { method: 'POST', body: { body } }),
  getActivity: (id) => request(`/leads/${id}/activity/`),
};

export { getTokens, setTokens, clearTokens };
