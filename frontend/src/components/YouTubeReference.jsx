import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from 'react';

let library;
function loadLibrary() {
  library ??= new Promise((resolve, reject) => {
    if (window.YT?.Player) { resolve(window.YT); return; }
    window.onYouTubeIframeAPIReady = () => resolve(window.YT);
    const script = document.createElement('script');
    script.src = 'https://www.youtube.com/iframe_api';
    script.onerror = () => { library = undefined; reject(new Error('YouTube is blocked')); };
    document.head.append(script);
  });
  return library;
}

/** A YouTube clip that loops and can be read like a <video>: ref.current.currentTime. */
const YouTubeReference = forwardRef(function YouTubeReference({ id, title, speed, onFail }, ref) {
  const host = useRef(null);
  const state = useRef({ player: null, seen: -1, at: 0 });
  const wanted = useRef(speed);
  const failed = useRef(onFail);
  const [ready, setReady] = useState(false);
  failed.current = onFail;
  wanted.current = speed;

  useEffect(() => {
    let stopped = false;
    const own = state.current;
    const frame = document.createElement('div');
    host.current.append(frame);
    setReady(false);
    loadLibrary().then((YT) => {
      if (stopped) return;
      own.player = new YT.Player(frame, {
        videoId: id, host: 'https://www.youtube-nocookie.com', width: '100%', height: '100%',
        playerVars: { autoplay: 1, mute: 1, playsinline: 1, rel: 0, modestbranding: 1 },
        events: {
          onReady: ({ target }) => { target.mute(); target.setPlaybackRate(wanted.current); target.playVideo(); setReady(true); },
          onStateChange: ({ target, data }) => { if (data === YT.PlayerState.ENDED) { target.seekTo(0); target.playVideo(); } },
          onError: () => failed.current(),
        },
      });
    }).catch(() => { if (!stopped) failed.current(); });
    return () => {
      stopped = true;
      own.player?.destroy?.();
      own.player = null;
      own.seen = -1;
      frame.remove();
    };
  }, [id]);
  useEffect(() => { if (ready) state.current.player?.setPlaybackRate(speed); }, [speed, ready]);

  useImperativeHandle(ref, () => ({
    // YouTube reports its time only a few times a second, so count on between reports.
    get currentTime() {
      const own = state.current, now = performance.now();
      if (!own.player?.getCurrentTime) return 0;
      const time = own.player.getCurrentTime() || 0;
      if (time !== own.seen) { own.seen = time; own.at = now; }
      const running = own.player.getPlayerState?.() === 1;
      return time + (running ? Math.min(0.4, ((now - own.at) / 1000) * (own.player.getPlaybackRate?.() || 1)) : 0);
    },
    set playbackRate(value) { state.current.player?.setPlaybackRate?.(value); },
  }), []);

  return <div ref={host} title={title} className="aspect-video w-full overflow-hidden rounded-xl bg-ink [&>iframe]:h-full [&>iframe]:w-full" />;
});

export default YouTubeReference;
