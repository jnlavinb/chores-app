// frontend/app/login/page.tsx

import { Suspense } from 'react';
import LoginForm from './LoginForm';

// Un componente de carga simple para el Suspense
function LoadingFallback() {
  return <div className="flex items-center justify-center h-screen">Loading...</div>;
}

export default function LoginPage() {
  return (
    <Suspense fallback={<LoadingFallback />}>
      <LoginForm />
    </Suspense>
  );
}
