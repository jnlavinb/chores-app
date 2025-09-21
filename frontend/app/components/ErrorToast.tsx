// frontend/app/components/ErrorToast.tsx
"use client";

import { useErrorStore } from '../store/useErrorStore';

export default function ErrorToast() {
  const { error, clearError } = useErrorStore();

  if (!error) {
    return null;
  }

  return (
    <div 
      className="fixed bottom-5 right-5 bg-red-600 text-white py-3 px-5 rounded-lg shadow-lg flex items-center gap-4 z-50 animate-fade-in-up"
      role="alert"
    >
      <span>{error}</span>
      <button
        onClick={clearError}
        className="text-xl font-bold hover:text-red-200 transition-colors"
        aria-label="Close error message"
      >
        &times;
      </button>
    </div>
  );
}