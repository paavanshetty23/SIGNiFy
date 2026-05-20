import React from 'react';
import HeroSection from '../sections/HeroSection';
import HowItWorks from '../sections/HowItWorks';
import Features from '../sections/Features';

export default function HomePage() {
  return (
    <div className="pt-20">
      <HeroSection />
      <HowItWorks />
      <Features />
    </div>
  );
}
