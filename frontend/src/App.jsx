import { useState, useEffect } from 'react';
import { processVideo, processVideoGlb, getJobStatus, getResult, downloadResult, downloadGlb, downloadTranscript, previewGlb } from './api';
import GLBViewer from './components/GLBViewer';

function App() {
  const [inputMode, setInputMode] = useState('file');
  const [selectedFile, setSelectedFile] = useState(null);
  const [youtubeUrl, setYoutubeUrl] = useState('');
  const [jobId, setJobId] = useState(null);
  const [status, setStatus] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [renderGlb, setRenderGlb] = useState(true);

  useEffect(() => {
    if (!jobId || !isProcessing) return;

    const pollInterval = setInterval(async () => {
      try {
        const statusData = await getJobStatus(jobId);
        setStatus(statusData);

        if (statusData.status === 'done') {
          const resultData = await getResult(jobId);
          setResult(resultData);
          setIsProcessing(false);
          clearInterval(pollInterval);
        } else if (statusData.status === 'error') {
          setError(statusData.message || 'Processing failed');
          setIsProcessing(false);
          clearInterval(pollInterval);
        }
      } catch (err) {
        console.error('Status poll error:', err);
      }
    }, 2500);

    return () => clearInterval(pollInterval);
  }, [jobId, isProcessing]);

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    setSelectedFile(file);
    setError(null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setResult(null);
    setStatus(null);

    try {
      let response;
      
      if (inputMode === 'file') {
        if (!selectedFile) {
          setError('Please select a video file');
          return;
        }
        response = renderGlb
          ? await processVideoGlb(selectedFile, null)
          : await processVideo(selectedFile, null);
      } else {
        if (!youtubeUrl.trim()) {
          setError('Please enter a YouTube URL');
          return;
        }
        response = renderGlb
          ? await processVideoGlb(null, youtubeUrl)
          : await processVideo(null, youtubeUrl);
      }

      setJobId(response.job_id);
      setIsProcessing(true);
      setStatus({ status: 'processing', step: 'starting', message: 'Starting...' });
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Failed to start processing');
    }
  };

  const handleReset = () => {
    setJobId(null);
    setStatus(null);
    setResult(null);
    setError(null);
    setIsProcessing(false);
    setSelectedFile(null);
    setYoutubeUrl('');
  };

  const getProcessingSteps = () => {
    const baseSteps = [
      { key: 'starting', label: 'Starting' },
      { key: 'downloading', label: 'Downloading' },
      { key: 'extracting_audio', label: 'Extracting Audio' },
      { key: 'transcribing', label: 'Transcribing' },
      { key: 'extracting', label: 'Extracting Key Terms' },
    ];

    const allSteps = renderGlb
      ? [...baseSteps, { key: 'rendering_model', label: 'Rendering 3D Model' }]
      : baseSteps;

    const currentStepKey = status?.step || 'starting';
    const currentIndex = allSteps.findIndex(s => s.key === currentStepKey);

    return allSteps.map((step, index) => ({
      ...step,
      completed: index < currentIndex,
      active: index === currentIndex,
      pending: index > currentIndex,
    }));
  };

  const isGlbResult = Boolean(result?.glb_url);

  return (
    <div className="min-h-screen gradient-bg">
      <div className="container mx-auto px-4 py-12 max-w-4xl relative z-10">
        {/* Header */}
        <header className="text-center mb-10 animate-fade-in">
          <h1 className="text-5xl font-bold mb-3 tracking-tight bg-gradient-to-r from-blue-600 to-cyan-500 bg-clip-text text-transparent">
            Signify
          </h1>
          <p className="text-base text-gray-700 max-w-2xl mx-auto leading-relaxed">
            Transcribe video content and extract key phrases to support sign language translation and accessibility
          </p>
        </header>

        {/* Main Content */}
        <main>
          {!isProcessing && !result ? (
            /* Input Form */
            <div className="glass rounded-2xl p-8 max-w-2xl mx-auto animate-fade-in shadow-2xl">
              <form onSubmit={handleSubmit} className="space-y-6">
                {/* Mode Selection */}
                <div>
                  <label className="block text-sm font-medium text-gray-900 mb-3">
                    Input Source
                  </label>
                  <div className="flex gap-3">
                    <button
                      type="button"
                      onClick={() => setInputMode('file')}
                      className={`flex-1 px-6 py-3 text-sm font-medium rounded-xl transition-all duration-300 border ${
                        inputMode === 'file'
                          ? 'gradient-button text-white shadow-lg border-black'
                          : 'bg-white text-gray-800 hover:bg-gray-50 border-gray-300'
                      }`}
                    >
                      <span className="flex items-center justify-center gap-2">
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                        </svg>
                        Upload Video
                      </span>
                    </button>
                    <button
                      type="button"
                      onClick={() => setInputMode('youtube')}
                      className={`flex-1 px-6 py-3 text-sm font-medium rounded-xl transition-all duration-300 border ${
                        inputMode === 'youtube'
                          ? 'gradient-button text-white shadow-lg border-black'
                          : 'bg-white text-gray-800 hover:bg-gray-50 border-gray-300'
                      }`}
                    >
                      <span className="flex items-center justify-center gap-2">
                        <svg className="w-5 h-5 text-red-600" fill="currentColor" viewBox="0 0 24 24">
                          <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/>
                        </svg>
                        YouTube URL
                      </span>
                    </button>
                  </div>

                  <label className="flex items-center gap-3 mt-4 px-4 py-3 bg-white/70 rounded-xl border border-gray-200">
                    <input
                      type="checkbox"
                      checked={renderGlb}
                      onChange={(e) => setRenderGlb(e.target.checked)}
                      className="w-4 h-4 text-blue-600 rounded focus:ring-blue-500"
                    />
                    <span className="text-sm text-gray-900 font-medium">
                      Generate GLB model (sentiment-driven sign animation)
                    </span>
                  </label>
                </div>

                {/* File Upload */}
                {inputMode === 'file' && (
                  <div className="animate-slide-in">
                    <label className="block text-sm font-medium text-gray-900 mb-2">
                      Video File
                    </label>
                    <div className="relative">
                      <input
                        type="file"
                        accept="video/*,audio/*"
                        onChange={handleFileChange}
                        className="w-full px-4 py-3 text-sm bg-white border border-gray-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-gray-900 file:text-white hover:file:bg-gray-800 cursor-pointer"
                      />
                    </div>
                    {selectedFile && (
                      <p className="mt-2 text-sm text-gray-900 font-medium">
                        {selectedFile.name}
                      </p>
                    )}
                    <p className="mt-2 text-xs text-blue-600 font-medium">
                      Supported formats: MP4, AVI, MOV, WebM, MP3, WAV
                    </p>
                  </div>
                )}

                {/* YouTube URL */}
                {inputMode === 'youtube' && (
                  <div className="animate-slide-in">
                    <label className="block text-sm font-medium text-gray-900 mb-2">
                      YouTube URL
                    </label>
                    <input
                      type="text"
                      value={youtubeUrl}
                      onChange={(e) => setYoutubeUrl(e.target.value)}
                      placeholder="https://www.youtube.com/watch?v=..."
                      className="w-full px-4 py-3 text-sm bg-white border border-gray-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                    />
                    <p className="mt-2 text-xs text-blue-600 font-medium">
                      Paste a public YouTube video URL
                    </p>
                  </div>
                )}

                {/* Error Message */}
                {error && (
                  <div className="px-4 py-3 bg-red-100 border border-red-400 text-red-700 rounded-xl animate-slide-in">
                    <p className="text-sm font-medium">{error}</p>
                  </div>
                )}

                {/* Submit Button */}
                <button
                  type="submit"
                  className="w-full process-button text-white font-semibold py-4 px-6 rounded-xl transition-all duration-300 transform hover:scale-[1.02] hover:shadow-2xl"
                >
                  Process Video
                </button>
              </form>
            </div>
          ) : isProcessing ? (
            /* Processing Status */
            <div className="glass rounded-2xl p-8 max-w-2xl mx-auto animate-fade-in shadow-2xl">
              <div className="text-center mb-8">
                <div className="inline-block w-16 h-16 mb-6 animate-float">
                  <svg className="w-full h-full text-purple-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <h2 className="text-2xl font-semibold text-gray-900 mb-2">
                  Processing Your Video
                </h2>
                <p className="text-sm text-gray-700">
                  This may take a minute depending on video length
                </p>
              </div>

              {/* Progress Steps */}
              <div className="space-y-3 mb-8">
                {getProcessingSteps().map((step, index) => (
                  <div
                    key={step.key}
                    className={`flex items-center gap-4 p-4 rounded-xl transition-all duration-300 ${
                      step.completed
                        ? 'bg-white/80'
                        : step.active
                        ? 'bg-white/90 shadow-lg scale-105'
                        : 'bg-white/50 opacity-60'
                    }`}
                  >
                    <div
                      className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-sm font-semibold transition-all ${
                        step.completed
                          ? 'bg-gradient-to-r from-green-400 to-emerald-500 text-white'
                          : step.active
                          ? 'bg-gradient-to-r from-purple-500 to-cyan-500 text-white animate-pulse'
                          : 'bg-gray-300 text-gray-500'
                      }`}
                    >
                      {step.completed ? (
                        <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                          <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                        </svg>
                      ) : (
                        index + 1
                      )}
                    </div>
                    <span
                      className={`text-sm font-medium ${
                        step.completed || step.active ? 'text-gray-900' : 'text-gray-500'
                      }`}
                    >
                      {step.label}
                    </span>
                  </div>
                ))}
              </div>

              {/* Progress Bar */}
              <div className="w-full bg-gray-200/50 rounded-full h-2">
                <div
                  className="bg-gradient-to-r from-purple-500 to-cyan-500 h-2 rounded-full transition-all duration-500"
                  style={{
                    width: `${((getProcessingSteps().findIndex(s => s.active) + 1) / getProcessingSteps().length) * 100}%`,
                  }}
                ></div>
              </div>
            </div>
          ) : (
            /* Results Display */
            <div className="animate-fade-in space-y-6">
              {/* Action Bar */}
              <div className="flex justify-between items-center">
                <h2 className="text-2xl font-semibold text-gray-900">Results</h2>
                <button
                  onClick={handleReset}
                  className="px-5 py-2.5 text-sm font-medium text-gray-900 bg-white/80 hover:bg-white rounded-xl transition-all transform hover:scale-105 shadow-lg"
                >
                  New Video
                </button>
              </div>

              {isGlbResult ? (
                <div className="glass rounded-2xl p-6 shadow-2xl">
                  <h3 className="text-lg font-semibold text-gray-900 mb-4">
                    3D GLB Preview
                  </h3>
                  <GLBViewer url={previewGlb(result.job_id)} />
                </div>
              ) : (
                <div className="grid gap-6 md:grid-cols-2">
                  {/* Transcript */}
                  <div className="glass rounded-2xl p-6 shadow-2xl">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">
                      Full Transcript
                    </h3>
                    <div className="bg-white/80 rounded-xl p-4 max-h-96 overflow-y-auto">
                      <p className="text-sm text-gray-800 leading-relaxed whitespace-pre-wrap">
                        {result.transcript}
                      </p>
                    </div>
                  </div>

                  {/* Key Phrases */}
                  <div className="glass rounded-2xl p-6 shadow-2xl">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">
                      Key Phrases for Sign Language
                    </h3>
                    <div className="space-y-2 max-h-96 overflow-y-auto">
                      {result.key_units.slice(0, 20).map((unit, index) => (
                        <div
                          key={index}
                          className="flex items-center justify-between p-3 bg-white/80 rounded-xl hover:bg-white transition-all duration-200 transform hover:scale-105"
                        >
                          <span className="text-sm font-medium text-gray-900">
                            {unit.text}
                          </span>
                          <span className="text-xs font-semibold text-purple-600 bg-purple-100 px-3 py-1 rounded-lg">
                            {(unit.importance * 100).toFixed(0)}%
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* Download Button */}
              <div className="text-center flex flex-wrap gap-3 justify-center">
                {isGlbResult ? (
                  <>
                    <a
                      href={downloadTranscript(result.job_id)}
                      download
                      className="inline-block process-button text-white font-semibold py-3 px-8 rounded-xl transition-all duration-300 transform hover:scale-105 hover:shadow-2xl"
                    >
                      Download Transcript
                    </a>
                    <a
                      href={downloadGlb(result.job_id)}
                      download
                      className="inline-block px-8 py-3 rounded-xl font-semibold text-gray-900 bg-white/90 border border-gray-300 hover:bg-white transition-all duration-300 transform hover:scale-105 hover:shadow-2xl"
                    >
                      Download GLB
                    </a>
                  </>
                ) : (
                  <a
                    href={downloadResult(result.job_id)}
                    download
                    className="inline-block process-button text-white font-semibold py-3 px-8 rounded-xl transition-all duration-300 transform hover:scale-105 hover:shadow-2xl"
                  >
                    Download JSON
                  </a>
                )}
              </div>
            </div>
          )}
        </main>

        {/* Footer */}
        <footer className="mt-12 text-center">
          <p className="text-sm text-gray-600 font-medium">
            Supporting accessibility for the deaf and hard of hearing community
          </p>
        </footer>
      </div>
    </div>
  );
}

export default App;
