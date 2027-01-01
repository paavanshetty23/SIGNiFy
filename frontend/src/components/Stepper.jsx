import { Check } from 'lucide-react';

export default function Stepper({ steps, currentStep }) {
  return (
    <ol>
      {steps.map((step, index) => {
        const done = index < currentStep;
        const active = index === currentStep;
        return (
          <li key={step.key} aria-current={active ? 'step' : undefined}
            className={`flex items-center gap-4 rounded-lg px-4 py-3 ${active ? 'bg-mint' : ''} ${done || active ? '' : 'text-gray-500'}`}>
            <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full font-bold ${done ? 'bg-teal-700 text-white' : active ? 'bg-ink text-white' : 'bg-gray-100'}`}>
              {done ? <Check size={18} aria-label="Done" /> : index + 1}
            </span>
            <span>
              <span className="block text-lg font-semibold leading-tight">{step.label}</span>
              <span className="block text-base">{step.description}</span>
            </span>
          </li>
        );
      })}
    </ol>
  );
}
