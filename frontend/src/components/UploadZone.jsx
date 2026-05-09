import React, { useState, useRef } from 'react';
import { Upload, Play } from 'lucide-react';
import Card from './Card';
import Button from './Button';

export default function UploadZone({ onFileSelect, onUrlSubmit, isLoading = false }) {
  const [mode, setMode] = useState('file');
  const [youtubeUrl, setYoutubeUrl] = useState('');
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const fileInputRef = useRef(null);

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
    onFileSelect(file);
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
      <div className="flex gap-2 mb-6 bg-gray-100 p-1 rounded-lg w-fit">
        <button
          onClick={() => setMode('file')}
          className={`px-4 py-2 rounded-md font-medium transition-all ${
            mode === 'file'
              ? 'bg-white text-teal-600 shadow-sm'
              : 'text-gray-700 hover:text-gray-900'
          }`}
        >
          <Upload size={16} className="inline mr-2" />
          Upload File
        </button>
        <button
          onClick={() => setMode('youtube')}
          className={`px-4 py-2 rounded-md font-medium transition-all ${
            mode === 'youtube'
              ? 'bg-white text-teal-600 shadow-sm'
              : 'text-gray-700 hover:text-gray-900'
          }`}
        >
          <Play size={16} className="inline mr-2" />
          YouTube URL
        </button>
      </div>

      {/* File Upload Mode */}
      {mode === 'file' && (
        <Card className="animate-fade-in">
          <div
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
            className={`border-2 border-dashed rounded-lg p-12 text-center cursor-pointer transition-all ${
              dragActive
                ? 'border-teal-500 bg-teal-50'
                : 'border-gray-300 hover:border-teal-300'
            }`}
            onClick={() => fileInputRef.current?.click()}
          >
            <input
              ref={fileInputRef}
              type="file"
              onChange={handleFileInput}
              accept="video/*,audio/*"
              className="hidden"
              disabled={isLoading}
            />

            <div className="flex justify-center mb-4">
              <div className="w-16 h-16 rounded-full bg-teal-100 flex items-center justify-center">
                <Upload size={32} className="text-teal-600" />
              </div>
            </div>

            <h3 className="text-lg font-semibold text-gray-900 mb-2">
              Drop your video here or click to browse
            </h3>
            <p className="text-gray-600 mb-4">
              Supports MP4, WebM, MOV, AVI, MP3, WAV up to 500MB
            </p>

            {selectedFile && (
              <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded-lg">
                <p className="text-sm text-green-800 font-medium">
                  ✓ {selectedFile.name}
                </p>
              </div>
            )}
          </div>
        </Card>
      )}

      {/* YouTube URL Mode */}
      {mode === 'youtube' && (
        <Card className="animate-fade-in">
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
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-teal-500 focus:border-transparent"
                disabled={isLoading}
              />
            </div>
            <p className="text-sm text-gray-600">
              Paste the URL of any public YouTube video to transcribe
            </p>
          </div>
        </Card>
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
          Process Video
        </Button>
      </div>
    </div>
  );
}
