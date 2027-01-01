// Answers the page's API calls on the public website, where there is no backend.
import { link } from './site';

const REVIEWS = 'signify-reviews';
const jobs = new Map();
const motions = new Map();
const waiting = new Map();
let worker, count = 0;

export const motionOf = (jobId) => motions.get(jobId);

export function savedReviews() {
  try { return JSON.parse(localStorage.getItem(REVIEWS)) || {}; } catch { return {}; }
}

function ask(message) {
  if (!worker) {
    worker = new Worker(new URL('./engineWorker.js', import.meta.url), { type: 'module' });
    worker.onmessage = ({ data }) => {
      waiting.get(data.id)?.(data);
      waiting.delete(data.id);
    };
    worker.onerror = (event) => {
      event.preventDefault();
      for (const finish of waiting.values()) finish({ error: 'This browser could not start the sentence engine. Please try a recent Chrome, Edge, Firefox or Safari.' });
      waiting.clear();
      worker.terminate();
      worker = undefined;
    };
  }
  return new Promise((resolve) => {
    const id = ++count;
    waiting.set(id, resolve);
    worker.postMessage({ id, base: new URL(link('/'), window.location.origin).href, ...message });
  });
}

async function preview({ text, mode, tone }) {
  const clean = text.split(/\s+/).filter(Boolean).join(' ');
  const jobId = `site-${jobs.size + 1}`;
  const result = ask({ text: clean, mode, tone }).then(({ error, result: built }) => {
    if (error) return { error };
    const shared = { job_id: jobId, text: clean, source_type: 'text', sign_language: 'isl' };
    if (built.plan) return { ...shared, render_status: 'plan_only', grammar_plan: built.plan };
    // Keep one movement in memory; they are large.
    for (const url of motions.values()) URL.revokeObjectURL(url);
    motions.clear();
    motions.set(jobId, URL.createObjectURL(new Blob([JSON.stringify(built.motion)], { type: 'application/json' })));
    return { ...shared, render_status: 'completed', animation: built.animation };
  });
  jobs.set(jobId, result);
  return { job_id: jobId };
}

async function file(path, signal) {
  const response = await fetch(link(`/data/${path}`), { signal });
  if (!response.ok) throw new Error('This page could not load its data. Check your connection and reload.');
  return response.json();
}

async function answer({ method, url, data, signal }) {
  const body = typeof data === 'string' ? JSON.parse(data) : data;
  const part = url.split('/').filter(Boolean);
  if (url === '/isl-library') return file('library.json', signal);
  if (url === '/preview-text') return preview(body);
  if (part[0] === 'job-status') {
    const { error } = await jobs.get(part[1]);
    return error ? { status: 'error', message: error } : { status: 'done' };
  }
  if (part[0] === 'result') return jobs.get(part[1]);
  if (url === '/signs') {
    const list = await file('signs.json', signal), mine = savedReviews();
    return { ...list, signs: list.signs.map((sign) => ({ ...sign, review: mine[sign.word] || null })) };
  }
  if (part[2] === 'timeline') return file(`signs/${part[1]}.timeline.json`, signal);
  if (part[2] === 'review' && method === 'post') {
    const mine = savedReviews(), { signs } = await file('signs.json');
    const word = signs.find((sign) => sign.slug === part[1]).word;
    if (body.decision === 'clear') delete mine[word];
    else mine[word] = { ...body, date: new Date().toLocaleDateString('en-CA') };
    try { localStorage.setItem(REVIEWS, JSON.stringify(mine)); } catch { throw new Error('This browser blocks saving. Turn off private browsing and try again.'); }
    return mine[word] || null;
  }
  throw new Error('This feature is not available on the website.');
}

export async function staticAdapter(config) {
  return { data: await answer(config), status: 200, statusText: 'OK', headers: {}, config };
}
