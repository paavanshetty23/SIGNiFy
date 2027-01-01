import { useState } from 'react';
import { Menu, X } from 'lucide-react';
import logo from '../imgs/logo.svg';
import { goTo } from '../navigate';
import { link, SITE } from '../site';

// Video upload needs the backend, so the public website leaves it out.
const LINKS = [
  { href: '/library', label: 'Sign library', page: 'library' },
  { href: '/process', label: 'Video to signing', page: 'process' },
  { href: '/review', label: 'Review signs', page: 'review' },
  { href: '/#about', label: 'About', page: 'home' },
].filter((item) => !SITE || item.page !== 'process');

export default function Navbar({ currentPage = 'home' }) {
  const [isOpen, setIsOpen] = useState(false);
  const home = currentPage === 'home';
  const follow = (event, item) => {
    goTo(event, item.href, item.page);
    setIsOpen(false);
  };
  const isCurrent = (item) => item.page === currentPage && !item.href.includes('#');

  return (
    <nav aria-label="Main" className={`sticky top-0 z-50 ${home ? 'bg-mint' : 'border-b border-line bg-white'}`}>
      <div className="wrap flex h-16 items-center justify-between">
        <a href={link('/')} onClick={(event) => follow(event, { href: '/', page: 'home' })} className="flex items-center gap-2" aria-label="Signify home">
          <img src={logo} alt="" className="h-[3.25rem] w-auto" />
          <span className="text-2xl font-extrabold tracking-tight">Signify</span>
        </a>
        <ul className="hidden gap-7 md:flex">
          {LINKS.map((item) => (
            <li key={item.label}>
              <a href={link(item.href)} onClick={(event) => follow(event, item)} aria-current={isCurrent(item) ? 'page' : undefined}
                className={`font-semibold decoration-[3px] underline-offset-8 hover:underline ${isCurrent(item) ? 'underline' : ''}`}>{item.label}</a>
            </li>
          ))}
        </ul>
        <button type="button" onClick={() => setIsOpen(!isOpen)} className="-mr-2 p-2 md:hidden" aria-expanded={isOpen} aria-label={isOpen ? 'Close menu' : 'Open menu'}>
          {isOpen ? <X size={26} /> : <Menu size={26} />}
        </button>
      </div>
      {isOpen && (
        <ul className="wrap pb-4 md:hidden">
          {LINKS.map((item) => (
            <li key={item.label}>
              <a href={link(item.href)} onClick={(event) => follow(event, item)} aria-current={isCurrent(item) ? 'page' : undefined} className="block py-2.5 text-xl font-semibold">{item.label}</a>
            </li>
          ))}
        </ul>
      )}
    </nav>
  );
}
