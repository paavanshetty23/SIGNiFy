import React from 'react';
import { Upload } from 'lucide-react';
import introImage from '../imgs/intro.png';

export default function HeroSection() {
  return (
    <section className="relative pt-32 pb-20 overflow-hidden">
      {/* Background Gradient Mesh */}
      <div className="absolute inset-0 gradient-mesh opacity-40" />
      
      {/* Decorative Elements */}
      <div className="absolute top-20 right-10 w-72 h-72 bg-teal-200 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-float" />
      <div className="absolute bottom-0 left-10 w-72 h-72 bg-yellow-200 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-float animation-delay-2000" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
          {/* Left: Content */}
          <div className="animate-slide-in-left">
            <h1 className="text-4xl lg:text-6xl font-bold text-gray-900 mb-6 leading-tight">
              Transform Speech Into{' '}
              <span className="text-gradient">Sign Language Intelligence</span>
            </h1>

            <p className="text-lg text-gray-600 mb-8 max-w-lg leading-relaxed">
              Powered by AI-driven transcription and NLP extraction. Signify automatically converts video content into structured data optimized for sign language animation and accessibility.
            </p>

            {/* (Trust signals removed as requested) */}

            {/* CTAs */}
            <div className="flex flex-col sm:flex-row gap-4">
              <a href="#upload" className="btn btn-primary text-base">
                <Upload size={20} />
                Upload Your First Video
              </a>
            </div>
          </div>

          {/* Right: Intro visual */}
          <div className="relative animate-slide-in-right">
            <div className="relative rounded-2xl overflow-hidden border border-white/60 shadow-2xl bg-white/40 backdrop-blur-sm">
              <img
                src={introImage}
                alt="Signify intro workflow"
                className="w-full h-auto object-cover"
                loading="lazy"
              />
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

