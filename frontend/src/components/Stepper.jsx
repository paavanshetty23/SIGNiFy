import React from 'react';
import { Check } from 'lucide-react';

export default function Stepper({ steps, currentStep }) {
  return (
    <div className="w-full">
      <div className="space-y-4">
        {steps.map((step, index) => {
          const isCompleted = index < currentStep;
          const isActive = index === currentStep;

          return (
            <div key={step.key} className="flex items-start gap-4">
              {/* Step Circle */}
              <div
                className={`flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center font-semibold transition-all ${
                  isCompleted
                    ? 'bg-green-500 text-white'
                    : isActive
                    ? 'bg-gradient-to-r from-teal-500 to-teal-600 text-white animate-pulse'
                    : 'bg-gray-200 text-gray-600'
                }`}
              >
                {isCompleted ? (
                  <Check size={20} />
                ) : (
                  index + 1
                )}
              </div>

              {/* Step Content */}
              <div className="flex-1 pt-1">
                <h4
                  className={`font-semibold transition-colors ${
                    isCompleted || isActive
                      ? 'text-gray-900'
                      : 'text-gray-500'
                  }`}
                >
                  {step.label}
                </h4>
                {step.description && (
                  <p className="text-sm text-gray-600 mt-1">
                    {step.description}
                  </p>
                )}
              </div>

              {/* Progress Bar */}
              {index < steps.length - 1 && (
                <div className="absolute left-5 top-16 bottom-0 w-0.5 bg-gray-200">
                  <div
                    className={`w-full transition-all duration-300 ${
                      isCompleted ? 'bg-green-500' : 'bg-gray-200'
                    }`}
                    style={{ height: '100%' }}
                  />
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
