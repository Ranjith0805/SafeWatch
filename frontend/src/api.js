// All calls to the FastAPI backend live here, so the rest of the app never builds URLs by hand.
const RAW = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')
export const API_URL = /^https?:\/\//.test(RAW) ? RAW : 'https://' + RAW

async function handle(res) {
  if (!res.ok) {
    let msg = `Server error ${res.status}`
    try { msg = (await res.json()).detail || msg } catch { /* not JSON */ }
    throw new Error(msg)
  }
  return res.json()
}

export const getHealth = () => fetch(`${API_URL}/health`).then(handle)
export const getConfig = () => fetch(`${API_URL}/api/config`).then(handle)

export function analyzeVideo(file, useAudio = true) {
  const body = new FormData()
  body.append('file', file)
  return fetch(`${API_URL}/api/analyze?use_audio=${useAudio}`, { method: 'POST', body }).then(handle)
}

export function analyzeFrames(frames) {
  return fetch(`${API_URL}/api/live`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ frames }),
  }).then(handle)
}

export const alarmUrl = `${API_URL}/api/alarm.wav`
