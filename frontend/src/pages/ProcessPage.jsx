import React, { useState, useEffect } from 'react';
import { processVideo, processVideoGlb, getJobStatus, getResult, downloadResult, downloadGlb, downloadTranscript, previewGlb } from '../api';
import GLBViewer from '../components/GLBViewer';
import VideoPlayer from '../components/VideoPlayer';
import UploadZone from '../components/UploadZone';
import Stepper from '../components/Stepper';
import Card from '../components/Card';
import Button from '../components/Button';
import { Download, Home, RotateCcw } from 'lucide-react';

export default function ProcessPage() {
  const [inputMode, setInputMode] = useState('file');
  const [selectedFile, setSelectedFile] = useState(null);
  const [youtubeUrl, setYoutubeUrl] = useState('');
  const [jobId, setJobId] = useState(null);
  const [status, setStatus] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [renderGlb, setRenderGlb] = useState(true);

  const processingSteps = [
    { key: 'starting', label: 'Starting', description: 'Initializing pipeline' },
    { key: 'downloading', label: 'Downloading', description: 'Fetching media' },
    { key: 'extracting_audio', label: 'Extracting Audio', description: 'Processing audio' },
    { key: 'transcribing', label: 'Transcribing', description: 'Converting speech to text' },
    { key: 'extracting', label: 'Extracting Phrases', description: 'Analyzing content' },
    ...(renderGlb ? [{ key: 'rendering_model', label: 'Rendering Model', description: 'Generating 3D avatar' }] : []),
  ];

  // Polling effect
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

  const handleFileSelect = async (file) => {
    setSelectedFile(file);
    setError(null);
    setResult(null);
    setStatus(null);

    try {
      const response = renderGlb
        ? await processVideoGlb(file, null)
        : await processVideo(file, null);

      setJobId(response.job_id);
      setIsProcessing(true);
      setStatus({ status: 'processing', step: 'starting', message: 'Starting...' });
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Failed to start processing');
    }
  };

  const handleUrlSubmit = async (url) => {
    setYoutubeUrl(url);
    setError(null);
    setResult(null);
    setStatus(null);

    try {
      const response = renderGlb
        ? await processVideoGlb(null, url)
        : await processVideo(null, url);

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

  const getCurrentStepIndex = () => {
    if (!status) return 0;
    return processingSteps.findIndex(s => s.key === status.step) || 0;
  };

  const isGlbResult = Boolean(result?.glb_url);

  return (
    <div className="min-h-screen pt-24 pb-20">
      <div className="max-w-5xl mx-auto px-4">
        {/* Main States */}
        {!isProcessing && !result ? (
          // Upload State
          <div className="animate-fade-in">
            <div className="mb-12">
              <h1 className="text-4xl font-bold text-gray-900 mb-2">
                Process Your Video
              </h1>
              <p className="text-lg text-gray-600">
                Upload a file or YouTube URL to transcribe and extract key phrases
              </p>
            </div>

            <UploadZone 
              onFileSelect={handleFileSelect}
              onUrlSubmit={handleUrlSubmit}
              isLoading={isProcessing}
            />

            {/* Error Display */}
            {error && (
              <div className="mt-6 p-4 bg-red-50 border border-red-200 rounded-lg animate-fade-in">
                <p className="text-red-800 font-medium">{error}</p>
              </div>
            )}
          </div>
        ) : isProcessing ? (
          // Processing State
          <div className="animate-fade-in">
            <div className="text-center mb-12">
              <div className="w-20 h-20 rounded-full bg-gradient-to-br from-teal-100 to-teal-50 flex items-center justify-center mx-auto mb-6 animate-float">
                <div className="w-12 h-12 border-4 border-teal-200 border-t-teal-600 rounded-full animate-spin" />
              </div>
              <h2 className="text-3xl font-bold text-gray-900 mb-2">
                Processing Your Video
              </h2>
              <p className="text-gray-600">
                This typically takes 1-3 minutes depending on video length
              </p>
            </div>

            <div className="bg-white rounded-xl p-8 border border-gray-200">
              <Stepper steps={processingSteps} currentStep={getCurrentStepIndex()} />
            </div>

            {/* Progress Bar */}
            <div className="mt-8">
              <div className="flex justify-between items-center mb-2">
                <span className="text-sm font-semibold text-gray-700">Overall Progress</span>
                <span className="text-sm font-bold text-teal-600">
                  {Math.round((getCurrentStepIndex() / processingSteps.length) * 100)}%
                </span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2 overflow-hidden">
                <div
                  className="bg-gradient-to-r from-teal-500 to-teal-600 h-full rounded-full transition-all duration-500"
                  style={{
                    width: `${((getCurrentStepIndex() + 1) / processingSteps.length) * 100}%`,
                  }}
                />
              </div>
            </div>
          </div>
        ) : (
          // Results State
          <div className="animate-fade-in">
            <div className="flex items-center justify-between mb-8">
              <div>
                <h2 className="text-3xl font-bold text-gray-900">
                  ✓ Processing Complete
                </h2>
                <p className="text-gray-600 mt-1">Your video has been successfully transcribed and analyzed</p>
              </div>
              <Button onClick={handleReset} variant="secondary" size="lg">
                <RotateCcw size={20} />
                Process Another
              </Button>
            </div>

            {isGlbResult ? (
              // GLB Results
              <div className="space-y-6">
                {/* Original Video and 3D Avatar Side-by-Side */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <Card>
                    <h3 className="text-xl font-bold text-gray-900 mb-4">
                      Original Video
                    </h3>
                    <div className="bg-gray-900 rounded-lg overflow-hidden">
                      <VideoPlayer result={result} jobId={result.job_id} />
                    </div>
                  </Card>

                  <Card>
                    <h3 className="text-xl font-bold text-gray-900 mb-4">
                      3D Sign Language Avatar
                    </h3>
                    <div className="bg-gray-100 rounded-lg overflow-hidden h-96">
                      <GLBViewer url={previewGlb(result.job_id, result.generated_at || Date.now())} />
                    </div>
                  </Card>
                </div>

                <Card>
                  <h3 className="text-xl font-bold text-gray-900 mb-4">
                    Transcript
                  </h3>
                  <div className="bg-gray-50 rounded-lg p-4 max-h-64 overflow-y-auto">
                    <p className="text-gray-800 leading-relaxed whitespace-pre-wrap">
                      {result.transcript}
                    </p>
                  </div>
                </Card>

                <Card>
                  <h3 className="text-xl font-bold text-gray-900 mb-4">
                    Key Phrases
                  </h3>
                  <div className="space-y-2 max-h-64 overflow-y-auto">
                    {result.key_units?.slice(0, 20).map((unit, index) => (
                      <div
                        key={index}
                        className="flex items-center justify-between p-3 bg-gray-50 rounded-lg hover:bg-teal-50 transition"
                      >
                        <span className="font-medium text-gray-900">
                          {unit.text}
                        </span>
                        <span className="text-xs font-bold bg-teal-100 text-teal-700 px-3 py-1 rounded-full">
                          {(unit.importance * 100).toFixed(0)}%
                        </span>
                      </div>
                    ))}
                  </div>
                </Card>

                {/* Downloads */}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <a
                    href={downloadTranscript(result.job_id)}
                    download
                    className="btn btn-primary text-center"
                  >
                    <Download size={20} />
                    Download Transcript
                  </a>
                  <a
                    href={downloadGlb(result.job_id)}
                    download
                    className="btn btn-primary text-center"
                  >
                    <Download size={20} />
                    Download GLB Model
                  </a>
                  <a
                    href={downloadResult(result.job_id)}
                    download
                    className="btn btn-secondary text-center"
                  >
                    <Download size={20} />
                    Download JSON
                  </a>
                </div>
              </div>
            ) : (
              // Text Results
              <div className="space-y-6">
                <Card>
                  <h3 className="text-xl font-bold text-gray-900 mb-4">
                    Original Video
                  </h3>
                  <div className="bg-gray-900 rounded-lg overflow-hidden">
                    <VideoPlayer result={result} jobId={result.job_id} />
                  </div>
                </Card>

                <Card>
                  <h3 className="text-xl font-bold text-gray-900 mb-4">
                    Full Transcript
                  </h3>
                  <div className="bg-gray-50 rounded-lg p-4 max-h-96 overflow-y-auto">
                    <p className="text-gray-800 leading-relaxed whitespace-pre-wrap">
                      {result.transcript}
                    </p>
                  </div>
                </Card>

                <Card>
                  <h3 className="text-xl font-bold text-gray-900 mb-4">
                    Key Phrases for Sign Language
                  </h3>
                  <div className="space-y-2 max-h-96 overflow-y-auto">
                    {result.key_units?.slice(0, 20).map((unit, index) => (
                      <div
                        key={index}
                        className="flex items-center justify-between p-3 bg-gray-50 rounded-lg hover:bg-teal-50 transition"
                      >
                        <span className="font-medium text-gray-900">
                          {unit.text}
                        </span>
                        <span className="text-xs font-bold bg-teal-100 text-teal-700 px-3 py-1 rounded-full">
                          {(unit.importance * 100).toFixed(0)}%
                        </span>
                      </div>
                    ))}
                  </div>
                </Card>

                {/* Downloads */}
                <div className="flex flex-wrap gap-4">
                  <a
                    href={downloadTranscript(result.job_id)}
                    download
                    className="btn btn-primary"
                  >
                    <Download size={20} />
                    Download Transcript
                  </a>
                  <a
                    href={downloadResult(result.job_id)}
                    download
                    className="btn btn-secondary"
                  >
                    <Download size={20} />
                    Download JSON
                  </a>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
