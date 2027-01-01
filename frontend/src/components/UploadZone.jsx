import { useState } from 'react';
import { Upload, Play } from 'lucide-react';
import Button from './Button';

export default function UploadZone({ onFileSelect, onUrlSubmit, isLoading = false, allowYoutube = true }) {
  const [mode, setMode] = useState('file');
  const [youtubeUrl, setYoutubeUrl] = useState('');
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(e.type === 'dragenter' || e.type === 'dragover');
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    const files = e.dataTransfer.files;
    if (files && files[0]) {
      handleFile(files[0]);
    }
  };

  const handleFile = (file) => {
    setSelectedFile(file);
  };

  const handleFileInput = (e) => {
    if (e.target.files && e.target.files[0]) {
      handleFile(e.target.files[0]);
    }
  };

  const handleUrlSubmit = () => {
    if (youtubeUrl.trim()) {
      onUrlSubmit(youtubeUrl);
    }
  };

  return (
    <div id="upload" className="w-full">
      {/* Mode Tabs */}
      {allowYoutube && <div className="flex gap-1 mb-4" role="group" aria-label="Video source">
        <button
          type="button"
          aria-pressed={mode === 'file'}
          onClick={() => setMode('file')}
          className="toggle"
        >
          <Upload size={16} className="inline mr-2" />
          Upload File
        </button>
        <button
          type="button"
          aria-pressed={mode === 'youtube'}
          onClick={() => setMode('youtube')}
          className="toggle"
        >
          <Play size={16} className="inline mr-2" />
          YouTube URL
        </button>
      </div>}

      {/* File Upload Mode */}
      {mode === 'file' && (
        <label
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          className={`flex min-h-[22rem] cursor-pointer flex-col items-center justify-center rounded-2xl border-[3px] border-dashed border-ink p-8 text-center focus-within:outline focus-within:outline-[3px] focus-within:outline-offset-4 focus-within:outline-teal-700 ${
            dragActive ? 'bg-teal-300' : 'bg-mint hover:bg-teal-200'
          }`}
        >
          <input
            type="file"
            onChange={handleFileInput}
            accept="video/*,audio/*"
            className="sr-only"
            disabled={isLoading}
          />
          <Upload size={44} strokeWidth={2.25} />
          <span className="mt-4 max-w-full break-words text-3xl font-bold leading-tight">
            {selectedFile ? selectedFile.name : 'Drop a video here, or click to choose one'}
          </span>
          <span className="mt-3 max-w-[30rem]">
            {selectedFile ? 'Click to choose a different file.' : 'MP4, WebM, MOV, AVI, MKV, MP3, WAV or M4A, up to 100 MB. Clips of about 30 seconds work best.'}
          </span>
        </label>
      )}

      {/* YouTube URL Mode */}
      {mode === 'youtube' && (
        <div className="card p-6">
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-900 mb-2">
                YouTube URL
              </label>
              <input
                type="text"
                value={youtubeUrl}
                onChange={(e) => setYoutubeUrl(e.target.value)}
                placeholder="https://www.youtube.com/watch?v=..."
                className="w-full px-4 py-3"
                disabled={isLoading}
              />
            </div>
            <p className="text-sm text-gray-600">
              Paste the URL of any public YouTube video to transcribe
            </p>
          </div>
        </div>
      )}

      {/* Process Button */}
      <div className="mt-6 flex gap-3">
        <Button
          onClick={
            mode === 'file'
              ? () => selectedFile && onFileSelect(selectedFile)
              : handleUrlSubmit
          }
          disabled={
            isLoading || (mode === 'file' ? !selectedFile : !youtubeUrl.trim())
          }
          size="lg"
          className="w-full sm:w-auto"
        >
          Turn into signing
        </Button>
      </div>
    </div>
  );
}
