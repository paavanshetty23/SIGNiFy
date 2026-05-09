import React from 'react';
import { Upload, Zap, Brain, Sparkles } from 'lucide-react';
import Card from '../components/Card';

export default function HowItWorks() {
  const steps = [
    {
      icon: Upload,
      title: 'Upload Video',
      description: 'Upload a local file or paste a YouTube URL to get started'
    },
    {
      icon: Zap,
      title: 'AI Transcription',
      description: 'Powered by GROQ Whisper—fast, accurate speech recognition'
    },
    {
      icon: Brain,
      title: 'NLP Extraction',
      description: 'Intelligent key phrase extraction optimized for sign language'
    },
    {
      icon: Sparkles,
      title: 'Export & Animate',
      description: 'Download JSON or generate GLB 3D models for sign avatars'
    },
  ];

  return (
    <section id="how" className="py-20 bg-gradient-to-br from-gray-50 to-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="text-center mb-16 animate-fade-in">
          <h2 className="text-4xl lg:text-5xl font-bold text-gray-900 mb-4">
            How Signify Works
          </h2>
          <p className="text-lg text-gray-600 max-w-2xl mx-auto">
            A streamlined AI pipeline that transforms video into structured, actionable transcription data
          </p>
        </div>

        {/* Steps Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 stagger-children">
          {steps.map((step, index) => {
            const Icon = step.icon;
            return (
              <Card key={index} className="relative group">
                {/* Step Number Badge */}
                <div className="absolute -top-4 -right-4 w-10 h-10 rounded-full bg-gradient-to-br from-teal-500 to-teal-600 text-white flex items-center justify-center font-bold shadow-lg">
                  {index + 1}
                </div>

                {/* Icon */}
                <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-teal-100 to-teal-50 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                  <Icon size={28} className="text-teal-600" />
                </div>

                {/* Content */}
                <h3 className="text-xl font-bold text-gray-900 mb-2">
                  {step.title}
                </h3>
                <p className="text-gray-600">
                  {step.description}
                </p>

                {/* Connector Line (hidden on last) */}
                {index < steps.length - 1 && (
                  <div className="hidden lg:block absolute left-full top-1/2 -translate-y-1/2 w-8 h-0.5 bg-gradient-to-r from-teal-200 to-transparent" />
                )}
              </Card>
            );
          })}
        </div>

        {/* Bottom CTA */}
        <div className="text-center mt-16">
          <p className="text-gray-600 mb-6">
            Ready to get started? No credit card required.
          </p>
          <a href="#upload" className="btn btn-primary btn-lg">
            Try Signify Now
          </a>
        </div>
      </div>
    </section>
  );
}
