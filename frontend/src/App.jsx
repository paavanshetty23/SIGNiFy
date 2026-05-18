import React, { useState, useEffect } from 'react';
import Navbar from './layouts/Navbar';
import HomePage from './pages/HomePage';
import ProcessPage from './pages/ProcessPage';

function App() {
  const [currentPage, setCurrentPage] = useState(() => {
    // Support multiple SPA navigation styles: explicit pathname (/process),
    // query param (?page=process), or hash (#upload).
    const params = new URLSearchParams(window.location.search);
    if (window.location.pathname && window.location.pathname.includes('process')) {
      return 'process';
    }
    if (params.get('page') === 'process') return 'process';
    if (window.location.hash === '#upload') return 'process';
    return 'home';
  });

  useEffect(() => {
    const handleHashChange = () => {
      if (window.location.hash === '#upload') {
        setCurrentPage('process');
      }
    };

    window.addEventListener('hashchange', handleHashChange);
    // Listen for programmatic SPA navigation events
    const onNavigate = (e) => {
      const page = e?.detail;
      if (page === 'process') setCurrentPage('process');
      if (page === 'home') setCurrentPage('home');
    };
    // Handle browser back/forward navigation
    const onPop = () => {
      if (window.location.pathname && window.location.pathname.includes('process')) {
        setCurrentPage('process');
        return;
      }
      if (window.location.hash === '#upload') {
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
      <Navbar />
      <main className="flex-1">
        {currentPage === 'home' ? <HomePage /> : <ProcessPage />}
      </main>
    </div>
  );
}

export default App;
