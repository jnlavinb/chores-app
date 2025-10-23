// frontend/app/components/ErrorToast.tsx
"use client";

import { useErrorStore } from '../store/useErrorStore';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { AlertCircle, X } from 'lucide-react';
import { Button } from '@/components/ui/button';

export default function ErrorToast() {
  const { error, clearError } = useErrorStore();

  if (!error) {
    return null;
  }

  return (
    <Alert 
      variant="destructive" 
      className="fixed bottom-5 right-5 max-w-md z-50 animate-fade-in-up shadow-lg"
    >
      <AlertCircle className="h-4 w-4" />
      <AlertTitle>Error</AlertTitle>
      <AlertDescription className="flex items-center justify-between gap-4">
        <span>{error}</span>
        <Button
          variant="ghost"
          size="sm"
          onClick={clearError}
          className="h-6 w-6 p-0 hover:bg-destructive-foreground/10"
          aria-label="Close error message"
        >
          <X className="h-4 w-4" />
        </Button>
      </AlertDescription>
    </Alert>
  );
}