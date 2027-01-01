import { useState } from 'react';
import GLBViewer from './GLBViewer';
import VRMViewer from './VRMViewer';
import { SITE } from '../site';

export default function SigningAvatar(props) {
  const [style,setStyle] = useState('vrm');
  const hasMotion = Boolean(props.motionUrl);
  if (SITE) return <VRMViewer {...props} />;
  return <div className="space-y-3">
    <label className="flex flex-wrap items-center gap-3 font-semibold">Avatar
      <select aria-label="Avatar style" className="min-w-0 flex-1 px-3 py-2 font-normal" value={hasMotion ? style : 'original'} onChange={event => setStyle(event.target.value)}>
        <option value="vrm" disabled={!hasMotion}>Detailed hands (experimental)</option>
        <option value="original">Original avatar</option>
      </select>
    </label>
    {!hasMotion && <p className="text-gray-700">Build a new preview to use the avatar with detailed hands.</p>}
    {hasMotion && style === 'vrm' ? <VRMViewer {...props} /> : <GLBViewer {...props} />}
  </div>;
}
