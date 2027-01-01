import { lazy, Suspense, useState, useEffect } from 'react';
import { route, SITE } from './site';
import Navbar from './layouts/Navbar';
import Footer from './layouts/Footer';
import HomePage from './pages/HomePage';
import PageError from './components/PageError';

// The workbench pages carry the 3D tools, so load them only when opened.
const ProcessPage = lazy(() => import('./pages/ProcessPage'));
const LibraryPage = lazy(() => import('./pages/LibraryPage'));
const ReviewPage = lazy(() => import('./pages/ReviewPage'));

function App() {
  const [currentPage, setCurrentPage] = useState(() => {
    // Support multiple SPA navigation styles: explicit pathname (/process),
    // query param (?page=process), or hash (#upload).
    const params = new URLSearchParams(window.location.search);
    if (route() === '/library') return 'library';
    if (route() === '/review') return 'review';
    if (!SITE && route().includes('process')) {
      return 'process';
    }
    if (!SITE && params.get('page') === 'process') return 'process';
    if (!SITE && window.location.hash === '#upload') return 'process';
    return 'home';
  });

  useEffect(() => {
    const handleHashChange = () => {
      if (!SITE && window.location.hash === '#upload') {
        setCurrentPage('process');
      }
    };

    window.addEventListener('hashchange', handleHashChange);
    // Listen for programmatic SPA navigation events
    const onNavigate = (e) => {
      const page = e?.detail;
      if (page === 'process' || page === 'home' || page === 'library' || page === 'review') {
        setCurrentPage(page);
      }
    };
    // Handle browser back/forward navigation
    const onPop = () => {
      if (route() === '/library') { setCurrentPage('library'); return; }
      if (route() === '/review') { setCurrentPage('review'); return; }
      if (!SITE && route().includes('process')) {
        setCurrentPage('process');
        return;
      }
      if (!SITE && window.location.hash === '#upload') {
        setCurrentPage('process');
        return;
      }
      setCurrentPage('home');
    };
    window.addEventListener('navigate', onNavigate);
    window.addEventListener('popstate', onPop);
    return () => {
      window.removeEventListener('hashchange', handleHashChange);
      window.removeEventListener('navigate', onNavigate);
      window.removeEventListener('popstate', onPop);
    };
  }, []);

  return (
    <div className="min-h-screen flex flex-col">
      <Navbar currentPage={currentPage} />
      <main className="flex-1">
        <PageError key={currentPage}>
        <Suspense fallback={<p className="wrap py-20">Loading…</p>}>
          {currentPage === 'home' ? <HomePage /> : currentPage === 'library' ? <LibraryPage /> : currentPage === 'review' ? <ReviewPage /> : <ProcessPage />}
        </Suspense>
        </PageError>
      </main>
      <Footer />
    </div>
  );
}

export default App;
