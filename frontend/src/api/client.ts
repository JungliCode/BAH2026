// api/client.ts — Axios base client + interceptors

import axios from 'axios'

const BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export const api = axios.create({
  baseURL: `${BASE}/api/v1`,
  headers: { 'Content-Type': 'application/json' },
  timeout: 60_000,
})

// Log errors globally
api.interceptors.response.use(
  (r) => r,
  (err) => {
    console.error('[API]', err.config?.url, err.response?.status, err.message)
    return Promise.reject(err)
  }
)

export const WS_URL = BASE.replace(/^http/, 'ws')
