// frontend/app/login/LoginForm.tsx

"use client";

import { useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import { login } from '../services/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

export default function LoginForm() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  
  const router = useRouter();
  const searchParams = useSearchParams();
  const signupSuccess = searchParams.get('signup') === 'success';

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(''); // Para errores de validación del formulario
    if (!email || !password) {
      setError('Both email and password are required.');
      return;
    }
    setIsLoading(true);

    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);
    
    const success = await login(formData);

    if (success) {
      router.push('/chat');
    }
    
    // Si login() devuelve false, el Toast ya mostró el error.
    // Solo necesitamos detener el estado de carga.
    setIsLoading(false);
  };

  return (
    <div className="flex flex-col min-h-screen bg-gray-100">
      <header 
        className="flex items-center justify-between p-4 h-16"
        style={{ backgroundColor: 'hsl(209, 79%, 22%)' }}
      >
        <Link 
          href="/" 
          className="text-xl font-bold"
          style={{ color: 'white' }}
        >
          LOGO
        </Link>
        <Link 
          href="/" 
          className="p-2 rounded-full hover:opacity-80 transition-opacity"
          style={{ color: 'white' }}
          aria-label="Back to home"
        >
          <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </Link>
      </header>

      <main className="flex-grow flex items-center justify-center p-4">
        <div className="w-full max-w-4xl bg-white shadow-md rounded-lg grid grid-cols-1 md:grid-cols-2 overflow-hidden">
          <div className="p-8">
            <h1 className="text-2xl font-bold text-center mb-6 text-gray-800">
              Sign In to Your Account
            </h1>
            
            {signupSuccess && (
              <div className="bg-green-100 border border-green-400 text-green-700 px-4 py-3 rounded-md relative mb-4 text-center" role="alert">
                <span className="block sm:inline">Account created successfully! Please log in.</span>
              </div>
            )}
            
            <form className="space-y-4" onSubmit={handleSubmit}>
              <div>
                <label htmlFor="email" className="block text-sm font-medium text-gray-700">E-mail</label>
                <Input
                  type="email"
                  id="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  placeholder="tu@email.com"
                />
              </div>

              <div>
                <label htmlFor="password" className="block text-sm font-medium text-gray-700">Password</label>
                <Input
                  type="password"
                  id="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  placeholder="********"
                />
              </div>
              
              <div className="h-5 text-center">
                {error && <p className="text-sm text-red-500">{error}</p>}
              </div>

              <Button type="submit" className="w-full" disabled={isLoading}>
                {isLoading ? 'Loading...' : 'Login'}
              </Button>
            </form>
          </div>
          
          <div className="hidden md:flex items-center justify-center bg-gray-50 p-8">
             <div className="w-full h-full bg-gray-200 flex items-center justify-center rounded-lg">
              <svg className="w-16 h-16 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"></path></svg>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}