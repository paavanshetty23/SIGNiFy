// The public website is plain files without a backend (see tools/build_site.py).
export const SITE = import.meta.env?.VITE_SITE === '1';

// It can live under a folder, such as /SIGNiFy/ on GitHub Pages.
const BASE = (import.meta.env?.BASE_URL || '/').replace(/\/$/, '');
export const link = (path) => BASE + path;
export const route = () => (window.location.pathname.slice(BASE.length).replace(/\/$/, '') || '/');
