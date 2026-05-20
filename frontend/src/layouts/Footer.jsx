import React from 'react';
import { GitBranch, MessageCircle, Share2 } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="mt-20 border-t border-gray-100 bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8 mb-8">
          {/* Brand */}
          <div className="md:col-span-1">
            <div className="flex items-center gap-2 mb-3">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-teal-600 to-teal-700 flex items-center justify-center">
                <span className="text-white font-bold text-sm">S</span>
              </div>
              <span className="font-bold text-gray-900">Signify</span>
            </div>
            <p className="text-sm text-gray-600">
              AI-powered transcription for sign language accessibility
            </p>
          </div>

          {/* Product */}
          <div>
            <h4 className="font-semibold text-gray-900 mb-3">Product</h4>
            <ul className="space-y-2 text-sm">
              <li><a href="#features" className="text-gray-600 hover:text-teal-600">Features</a></li>
              <li><a href="#" className="text-gray-600 hover:text-teal-600">Pricing</a></li>
              <li><a href="#" className="text-gray-600 hover:text-teal-600">API Docs</a></li>
            </ul>
          </div>

          {/* Company */}
          <div>
            <h4 className="font-semibold text-gray-900 mb-3">Company</h4>
            <ul className="space-y-2 text-sm">
              <li><a href="#about" className="text-gray-600 hover:text-teal-600">About</a></li>
              <li><a href="#" className="text-gray-600 hover:text-teal-600">Blog</a></li>
              <li><a href="#" className="text-gray-600 hover:text-teal-600">Contact</a></li>
            </ul>
          </div>

          {/* Legal */}
          <div>
            <h4 className="font-semibold text-gray-900 mb-3">Legal</h4>
            <ul className="space-y-2 text-sm">
              <li><a href="#" className="text-gray-600 hover:text-teal-600">Privacy</a></li>
              <li><a href="#" className="text-gray-600 hover:text-teal-600">Terms</a></li>
              <li><a href="#" className="text-gray-600 hover:text-teal-600">License</a></li>
            </ul>
          </div>
        </div>

        {/* Divider */}
        <div className="border-t border-gray-200 pt-8">
          <div className="flex flex-col md:flex-row items-center justify-between">
            <p className="text-sm text-gray-600 mb-4 md:mb-0">
              © 2025 Signify. All rights reserved. Supporting accessibility for the deaf and hard of hearing.
            </p>
            
            {/* Social Links */}
            <div className="flex items-center gap-4">
              <a href="#" className="text-gray-600 hover:text-teal-600 transition">
                <GitBranch size={20} />
              </a>
              <a href="#" className="text-gray-600 hover:text-teal-600 transition">
                <MessageCircle size={20} />
              </a>
              <a href="#" className="text-gray-600 hover:text-teal-600 transition">
                <Share2 size={20} />
              </a>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
}
