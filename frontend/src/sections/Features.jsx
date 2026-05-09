import React from 'react';
import { FileText, Accessibility, Smile, Cog, Download, Zap } from 'lucide-react';
import Card from '../components/Card';

export default function Features() {
  const features = [
    {
      icon: FileText,
      title: 'High-Quality Transcription',
      description: 'Powered by GROQ Whisper Large V3 Turbo for industry-leading accuracy'
    },
    {
      icon: Accessibility,
      title: 'Accessibility First',
      description: 'Built for the deaf and hard of hearing community with inclusive design'
    },
    {
      icon: Cog,
      title: 'Blender Integration',
      description: 'Seamless export to Blender for custom animation workflows'
    },
    {
      icon: Download,
      title: 'GLB Export',
      description: 'Download 3D models in industry-standard GLB format'
    },
    {
      icon: Zap,
      title: 'Real-Time Processing',
      description: 'Watch progress as your video is transcribed and analyzed'
    },
  ];

  return (
    <section id="features" className="py-20">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="text-center mb-16 animate-fade-in">
          <h2 className="text-4xl lg:text-5xl font-bold text-gray-900 mb-4">
            Powerful Features
          </h2>
          <p className="text-lg text-gray-600 max-w-2xl mx-auto">
            Everything you need to create accessible sign language content at scale
          </p>
        </div>

        {/* Features Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 stagger-children">
          {features.map((feature, index) => {
            const Icon = feature.icon;
            return (
              <Card key={index} className="group">
                {/* Icon Container with Gradient Background */}
                <div className="w-12 h-12 rounded-lg bg-gradient-to-br from-teal-100 to-teal-50 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                  <Icon size={24} className="text-teal-600" />
                </div>

                {/* Content */}
                <h3 className="text-lg font-bold text-gray-900 mb-2">
                  {feature.title}
                </h3>
                <p className="text-gray-600">
                  {feature.description}
                </p>
              </Card>
            );
          })}
        </div>

        {/* About Section: project and creators */}
        <div id="about" className="mt-20 bg-gradient-to-br from-white to-gray-50 p-8 rounded-2xl shadow-md">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-start">
              <div>
                <h3 className="text-3xl font-bold text-gray-900 mb-4">About Signify</h3>
                <p className="text-gray-600 mb-4">
                  Signify is an accessibility-focused project that transcribes video content and extracts ranked key phrases to support sign language animation workflows. The platform combines high-quality STT with NLP to produce exportable data for animation and accessibility teams.
                </p>
                <p className="text-gray-600 mb-6">
                  Project repository and contributors are listed below.
                </p>
                <a href="https://github.com/paavanshetty23/SIGNiFy" target="_blank" rel="noopener noreferrer" className="btn btn-secondary inline-block">
                  Project Git Repository
                </a>
              </div>

              <div>
                <h4 className="text-xl font-semibold text-gray-900 mb-3">Creators</h4>
                <ul className="space-y-3">
                  <li>
                    <a className="text-teal-600 font-medium hover:underline" target="_blank" rel="noopener noreferrer" href="https://www.linkedin.com/in/paavan-shetty-419667259/">Paavan A Shetty</a>
                  </li>
                  <li>
                    <a className="text-teal-600 font-medium hover:underline" target="_blank" rel="noopener noreferrer" href="https://www.linkedin.com/in/sathya-pramodh-606877259/">N Sathya Pramodh</a>
                  </li>
                  <li>
                    <a className="text-teal-600 font-medium hover:underline" target="_blank" rel="noopener noreferrer" href="https://www.linkedin.com/in/pavithra-n-bisaleri11/">Pavithra N Bisaleri</a>
                  </li>
                  <li>
                    <a className="text-teal-600 font-medium hover:underline" target="_blank" rel="noopener noreferrer" href="https://www.linkedin.com/in/yashwini-raghavendran-044109313/">Yashwini R</a>
                  </li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
