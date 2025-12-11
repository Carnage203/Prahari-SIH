const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:4000/api';

const jsonHeaders = { 'Content-Type': 'application/json' };

export const api = {
  async get(path) {
    const res = await fetch(`${API_URL}${path}`);
    if (!res.ok) throw new Error(`API ${path} failed`);
    return res.json();
  },
  async post(path, body) {
    const res = await fetch(`${API_URL}${path}`, {
      method: 'POST',
      headers: jsonHeaders,
      body: JSON.stringify(body)
    });
    if (!res.ok) throw new Error(`API ${path} failed`);
    return res.json();
  }
};

