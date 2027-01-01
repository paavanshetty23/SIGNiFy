import { link } from './site';

// In-app navigation. App.jsx listens for the "navigate" event.
export function goTo(event, path, page) {
  if (event.metaKey || event.ctrlKey || event.shiftKey) return;
  event.preventDefault();
  window.history.pushState({}, '', link(path));
  window.dispatchEvent(new CustomEvent('navigate', { detail: page }));
  const hash = path.split('#')[1];
  if (hash) setTimeout(() => document.getElementById(hash)?.scrollIntoView(), 60);
  else window.scrollTo({ top: 0, behavior: 'instant' });
}
