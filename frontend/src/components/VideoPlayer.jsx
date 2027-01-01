import { useState, useEffect } from 'react';
import { AlertCircle } from 'lucide-react';

export default function VideoPlayer({ result, jobId, mediaRef, onTimeUpdate, onPlaybackChange, onLoadedMetadata }) {
  const [videoUrl, setVideoUrl] = useState('');
  const [isYouTube, setIsYouTube] = useState(false);
  const [youtubeVideoId, setYoutubeVideoId] = useState('');
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!result || !result.video_source) {
      setError('No video source information available');
      return;
    }

    const { type, original_name } = result.video_source;

    if (type === 'youtube') {
      // Extract YouTube video ID from URL
      const videoId = extractYouTubeVideoId(original_name);
      if (videoId) {
        setIsYouTube(true);
        setYoutubeVideoId(videoId);
      } else {
        setError('Invalid YouTube URL');
      }
    } else if (type === 'upload') {
      // Use the preview endpoint for uploaded videos
      setIsYouTube(false);
      setVideoUrl(`/api/preview-video/${jobId}`);
    } else {
      setError(`Unknown video source type: ${type}`);
    }
  }, [result, jobId]);

  const extractYouTubeVideoId = (url) => {
    // Handle different YouTube URL formats
    const patterns = [
      /(?:youtube\.com\/watch\?v=|youtu\.be\/)([^&\n?#]+)/,
      /(?:youtube\.com\/embed\/)([^&\n?#]+)/,
      /^([a-zA-Z0-9_-]{11})$/, // Direct video ID
    ];

    for (const pattern of patterns) {
      const match = url.match(pattern);
      if (match) return match[1];
    }
    return null;
  };

  return (
    <div className="w-full">
      {error && (
        <div className="flex items-center gap-2 p-4 bg-amber-50 border border-amber-200 rounded-lg">
          <AlertCircle size={20} className="text-amber-600" />
          <p className="text-amber-800">{error}</p>
        </div>
      )}

      {isYouTube && youtubeVideoId ? (
        <div className="relative w-full" style={{ paddingBottom: '56.25%', height: 0 }}>
          <iframe
            className="absolute top-0 left-0 w-full h-full rounded-lg"
            src={`https://www.youtube.com/embed/${youtubeVideoId}?autoplay=1`}
            title="YouTube video"
            frameBorder="0"
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
            allowFullScreen
          />
        </div>
      ) : videoUrl ? (
        <video
          ref={mediaRef}
          onTimeUpdate={onTimeUpdate}
          onSeeked={onTimeUpdate}
          onLoadedMetadata={onLoadedMetadata}
          onPlay={() => onPlaybackChange?.(true)}
          onPause={() => onPlaybackChange?.(false)}
          onEnded={() => onPlaybackChange?.(false)}
          controls
          className="w-full h-auto rounded-lg bg-gray-900"
          src={videoUrl}
        >
          Your browser does not support the video tag.
        </video>
      ) : null}
    </div>
  );
}
