import { goTo } from '../navigate';
import { link, SITE } from '../site';

export default function Footer() {
  return (
    <footer className="bg-ink text-white">
      <div className="wrap grid gap-8 py-12 md:grid-cols-[1.2fr_1fr]">
        <div>
          <p className="text-3xl font-extrabold tracking-tight">Signify</p>
          <p className="mt-2 max-w-[32rem] text-teal-100">
            A research and teaching prototype for Indian Sign Language. Its signing has not been approved by a fluent signer.
          </p>
        </div>
        <ul className="grid content-start gap-x-8 gap-y-2 font-semibold sm:grid-cols-2">
          <li><a className="hover:underline" href={link('/library')} onClick={(event) => goTo(event, '/library', 'library')}>Sign library</a></li>
          <li><a className="hover:underline" href="https://github.com/paavanshetty23/SIGNiFy" target="_blank" rel="noopener noreferrer">GitHub</a></li>
          {!SITE && <li><a className="hover:underline" href={link('/process')} onClick={(event) => goTo(event, '/process', 'process')}>Video to signing</a></li>}
          <li><a className="hover:underline" href="https://islrtc.nic.in/faq/" target="_blank" rel="noopener noreferrer">ISLRTC video terms</a></li>
          <li><a className="hover:underline" href={link('/review')} onClick={(event) => goTo(event, '/review', 'review')}>Review signs</a></li>
        </ul>
        <p className="text-sm text-teal-200 md:col-span-2">
          Avatar © 2022 pixiv Inc., <a className="underline" href="https://vrm.dev/licenses/1.0/" target="_blank" rel="noopener noreferrer">VRM Public License 1.0</a>. Typeface: Anek Latin by Ek Type.
        </p>
      </div>
    </footer>
  );
}
