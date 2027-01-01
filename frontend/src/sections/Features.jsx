import { BookOpen, Sparkles, ShieldCheck, PlayCircle, Download, Mic } from 'lucide-react';
import Card from '../components/Card';

export default function Features() {
  const features = [
    {
      icon: BookOpen,
      title: '20 ISLRTC-Referenced Signs',
      description: 'Every sign links to its exact original ISLRTC dictionary video, SHA-256 fingerprint, and review status.',
    },
    {
      icon: Sparkles,
      title: 'Stylized 3D Female Avatar',
      description: 'Procedural anime-inspired character with articulated fingers, layered hair, and continuous arm skinning.',
    },
    {
      icon: ShieldCheck,
      title: 'Honest Unsupported Handling',
      description: 'Words outside the reviewed vocabulary hold a clean neutral pose instead of inventing gestures.',
    },
    {
      icon: PlayCircle,
      title: 'Synchronized Playback & Seeking',
      description: 'Scrubbing, pausing, or seeking the video timeline keeps the 3D avatar locked to the media clock.',
    },
    {
      icon: Download,
      title: 'Portable GLB Export',
      description: 'Download animated 3D GLB files directly from either the text workbench or video pipeline.',
    },
    {
      icon: Mic,
      title: 'Groq Whisper Speech Alignment',
      description: 'Timestamped speech transcription pairs spoken clips with downloadable transcripts and 3D signing.',
    },
  ];

  const creators = [
    { name: 'Paavan A Shetty', initials: 'PS', url: 'https://www.linkedin.com/in/paavan-shetty-419667259/' },
    { name: 'N Sathya Pramodh', initials: 'SP', url: 'https://www.linkedin.com/in/sathya-pramodh-606877259/' },
    { name: 'Pavithra N Bisaleri', initials: 'PB', url: 'https://www.linkedin.com/in/pavithra-n-bisaleri11/' },
    { name: 'Yashwini R', initials: 'YR', url: 'https://www.linkedin.com/in/yashwini-raghavendran-044109313/' },
  ];

  return (
    <section id="features" className="py-20">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-14 animate-fade-in">
          <span className="inline-block px-3 py-1 rounded-full text-xs font-semibold uppercase tracking-wider bg-amber-50 text-amber-800 border border-amber-200 mb-3">
            Capabilities
          </span>
          <h2 className="text-3xl lg:text-4xl font-extrabold text-gray-900 mb-3">
            Designed for Clarity &amp; Trust
          </h2>
          <p className="text-base lg:text-lg text-gray-600 max-w-2xl mx-auto">
            Built around accurate reference motions, clear visual inspection, and honest boundaries
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 stagger-children">
          {features.map((feature, index) => {
            const Icon = feature.icon;
            return (
              <Card key={index} className="group rounded-2xl border-teal-900/10 bg-white/90">
                <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-teal-50 to-amber-50 border border-teal-100 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                  <Icon size={22} className="text-teal-700" />
                </div>

                <h3 className="text-lg font-bold text-gray-900 mb-2">
                  {feature.title}
                </h3>
                <p className="text-sm text-gray-600 leading-relaxed">
                  {feature.description}
                </p>
              </Card>
            );
          })}
        </div>

        <div id="about" className="mt-20 rounded-3xl bg-gradient-to-br from-white via-teal-50/40 to-amber-50/30 border border-teal-900/10 p-8 lg:p-10 shadow-lg">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
            <div className="lg:col-span-7">
              <span className="inline-block px-3 py-1 rounded-full text-xs font-semibold bg-teal-100/80 text-teal-900 mb-3">
                About the Project
              </span>
              <h3 className="text-2xl lg:text-3xl font-extrabold text-gray-900 mb-4">About Signify</h3>
              <p className="text-gray-600 mb-4 leading-relaxed">
                Signify is an accessibility-focused college project that pairs speech transcription with a source-backed 3D Indian Sign Language (ISL) avatar workbench. Rather than inventing unverified gestures, it prioritizes traceable ISLRTC references and clear signer-review tooling.
              </p>
              <a
                href="https://github.com/paavanshetty23/SIGNiFy"
                target="_blank"
                rel="noopener noreferrer"
                className="btn btn-secondary rounded-full inline-flex mt-2"
              >
                View GitHub Repository
              </a>
            </div>

            <div className="lg:col-span-5">
              <h4 className="text-sm font-bold uppercase tracking-wider text-gray-500 mb-4">Creators</h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-1 gap-3">
                {creators.map((person) => (
                  <a
                    key={person.name}
                    href={person.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-3 p-3 rounded-2xl bg-white/90 border border-teal-900/10 hover:border-teal-400 hover:shadow-sm transition group"
                  >
                    <div className="w-9 h-9 rounded-full bg-gradient-to-br from-teal-600 to-teal-700 text-white text-xs font-bold flex items-center justify-center flex-shrink-0">
                      {person.initials}
                    </div>
                    <span className="text-sm font-semibold text-gray-800 group-hover:text-teal-700 transition">
                      {person.name}
                    </span>
                  </a>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
