// frontend/app/components/AppHeader.tsx
'use client';

import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { Button } from '@/components/ui/button';
import { useAuthStore } from '@/app/store/useAuthStore';

export default function AppHeader() {
  const router = useRouter();
  const { currentUser, handleLogout } = useAuthStore();

  const onLogout = () => {
    handleLogout(router);
  };

  return (
    <header className="sticky top-0 z-50 h-16 px-4 md:px-8 flex items-center justify-between shadow-md" style={{ backgroundColor: 'hsl(209, 79%, 22%)', color: 'white' }}>
      {/* Left: Logo + Nav */}
      <div className="flex items-center gap-6">
        <Link href="/dashboard" className="text-xl font-bold hover:opacity-80 transition-opacity" style={{ color: 'white' }}>
          LOGO
        </Link>
        <nav className="hidden md:flex gap-2" aria-label="Main navigation">
          <Link href="/dashboard">
            <Button 
              variant="ghost" 
              className="hover:opacity-80"
              style={{ color: 'white' }}
            >
              Dashboard
            </Button>
          </Link>
          <Link href="/chat">
            <Button 
              variant="ghost" 
              className="hover:opacity-80"
              style={{ color: 'white' }}
            >
              Chat
            </Button>
          </Link>
        </nav>
      </div>

      {/* Right: User + Logout */}
      <div className="flex items-center gap-4">
        <span className="hidden sm:inline text-sm font-medium" style={{ color: 'white' }}>
          {currentUser?.name}
        </span>
        <Button 
          variant="outline" 
          size="sm"
          onClick={onLogout}
          aria-label="Cerrar sesión"
          className="bg-white hover:bg-gray-100"
          style={{ color: 'hsl(209, 79%, 22%)' }}
        >
          Logout
        </Button>
      </div>
    </header>
  );
}