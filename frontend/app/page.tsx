// app/page.tsx
import Link from 'next/link';
import { Button } from '@/components/ui/button';

export default function HomePage() {
  return (
    <main 
      className="flex flex-col items-center justify-center h-full text-center p-8"
      style={{ backgroundColor: 'hsl(209, 79%, 22%)' }}
    >
      {/* Logo */}
      <div 
        className="w-20 h-20 rounded-full flex items-center justify-center font-bold shadow-lg mb-6"
        style={{ backgroundColor: 'white', color: 'hsl(209, 79%, 22%)' }}
      >
        LOGO
      </div>

      {/* Título */}
      <h1 className="text-4xl md:text-6xl font-bold text-white mb-4">
        The Smartest Way to Organize Your Home
      </h1>

      {/* Descripción */}
      <p className="text-lg md:text-xl text-white/90 max-w-2xl mb-8">
        Our AI assistant helps you manage chores, reduce conflict, and bring harmony back to your home.
      </p>

      {/* Botones */}
      <div className="flex flex-col sm:flex-row gap-4">
        <Link href="/login">
          <Button 
            size="lg" 
            variant="secondary"
            className="min-w-[140px]"
          >
            Login
          </Button>
        </Link>
        <Link href="/signup">
          <Button 
            size="lg" 
            variant="outline" 
            className="bg-white text-primary hover:bg-white/90 min-w-[140px]"
            style={{ color: 'hsl(209, 79%, 22%)' }}
          >
            Sign Up
          </Button>
        </Link>
      </div>
    </main>
  );
}