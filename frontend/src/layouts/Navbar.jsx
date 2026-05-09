import React, { useState } from 'react';
import { Menu, X } from 'lucide-react';
import logo from '../imgs/logo.png';

export default function Navbar() {
  const [isOpen, setIsOpen] = useState(false);

  const navLinks = [
    { href: '#how', label: 'How It Works' },
    { href: '#features', label: 'Features' },
    { href: '#about', label: 'About' },
  ];

  return (
    <nav className="fixed top-0 left-0 right-0 z-50 bg-white/80 backdrop-blur-md border-b border-gray-100">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-20">
          {/* Logo */}
          <a
            href="/"
            onClick={(e) => {
              e.preventDefault();
              // SPA navigation: dispatch a navigate event consumed by App
              window.history.pushState({}, '', '/');
              window.dispatchEvent(new CustomEvent('navigate', { detail: 'home' }));
            }}
            className="flex items-center gap-2 flex-shrink-0 group"
            aria-label="Signify home"
          >
            <img src={logo} alt="Signify logo" className="h-10 w-auto" />
            <span className="brand-wordmark">Signify</span>
          </a>

          {/* Desktop Nav */}
          <div className="hidden md:flex items-center gap-8">
            {navLinks.map((link) => (
              <a
                key={link.href}
                href={link.href}
                className="text-sm font-medium text-gray-700 hover:text-teal-600 transition"
              >
                {link.label}
              </a>
            ))}
          </div>

          {/* CTA + Mobile Menu */}
          <div className="flex items-center gap-4">
            <a
              href="#upload"
              className="hidden sm:inline-flex btn btn-primary text-sm"
            >
              Try Signify
            </a>
            
            {/* Mobile Menu Button */}
            <button
              onClick={() => setIsOpen(!isOpen)}
              className="md:hidden p-2 text-gray-700 hover:text-teal-600"
              aria-label="Toggle menu"
            >
              {isOpen ? <X size={24} /> : <Menu size={24} />}
            </button>
          </div>
        </div>

        {/* Mobile Menu */}
        {isOpen && (
          <div className="md:hidden border-t border-gray-100 py-4">
            <div className="flex flex-col gap-3">
              {navLinks.map((link) => (
                <a
                  key={link.href}
                  href={link.href}
                  className="px-4 py-2 text-sm font-medium text-gray-700 hover:text-teal-600"
                  onClick={() => setIsOpen(false)}
                >
                  {link.label}
                </a>
              ))}
              <a
                href="#upload"
                className="btn btn-primary text-sm mx-4 text-center"
                onClick={() => setIsOpen(false)}
              >
                Try Signify
              </a>
            </div>
          </div>
        )}
      </div>
    </nav>
  );
}
