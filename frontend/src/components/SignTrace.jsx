import signTraces from '../data/signTraces.json';

const byWord = new Map(signTraces.map((sign) => [sign.word, sign]));

// Catmull-Rom as cubic Béziers, so each path is one flowing stroke through its points.
function smooth(points) {
  const at = (i) => points[Math.min(Math.max(i, 0), points.length - 1)];
  let path = `M${points[0].join(' ')}`;
  for (let i = 0; i < points.length - 1; i++) {
    const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    path += `C${[b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, c[0], c[1]].map((value) => value.toFixed(1)).join(' ')}`;
  }
  return path;
}

/** The path the fingertips of each hand take during a sign, drawn over a signer facing you. */
export default function SignTrace({ word, className = '', bodyClass = 'fill-teal-100' }) {
  const sign = byWord.get(word);
  return (
    <svg viewBox="8 2 84 84" className={className} aria-hidden="true">
      <g className={bodyClass}>
        <ellipse cx="50" cy="20" rx="9.5" ry="12" />
        <path d="M44 31h12v5c8 1 16 2 18 9l3 37H23l3-37c2-7 10-8 18-9z" />
      </g>
      {sign?.left && <path className="trace-path stroke-teal-500" pathLength="1" d={smooth(sign.left)} />}
      {sign?.right && <path className="trace-path stroke-ink" pathLength="1" d={smooth(sign.right)} />}
    </svg>
  );
}
