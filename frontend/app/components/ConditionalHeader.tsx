// frontend/app/components/ConditionalHeader.tsx
'use client';

import { usePathname } from 'next/navigation';
import AppHeader from './AppHeader';

const PUBLIC_ROUTES = ['/', '/login', '/signup'];

export default function ConditionalHeader() {
  const pathname = usePathname();
  const isPublicRoute = PUBLIC_ROUTES.includes(pathname);

  // No mostrar header en rutas públicas
  if (isPublicRoute) {
    return null;
  }

  return <AppHeader />;
}