import React, { useState, useEffect } from 'react';
import Navbar from './layouts/Navbar';
import HomePage from './pages/HomePage';
import ProcessPage from './pages/ProcessPage';

function App() {
  const [currentPage, setCurrentPage] = useState(() => {
    const params = new URLSearchParams(window.location.search);
    return params.get('page') === 'process' ? 'process' : 'home';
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
    window.addEventListener('navigate', onNavigate);
    return () => {
      window.removeEventListener('hashchange', handleHashChange);
      window.removeEventListener('navigate', onNavigate);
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
