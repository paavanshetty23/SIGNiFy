import React from 'react';

export default function Card({ children, className = '', hover = true, ...props }) {
  return (
    <div
      className={`card p-6 ${hover ? 'hover:shadow-xl' : ''} ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}
