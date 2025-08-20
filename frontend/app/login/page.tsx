// app/login/page.tsx

"use client";

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  
  const router = useRouter();

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    setError('');

    if (!email || !password) {
      setError('Both email and password are required.');
      return;
    }

    // Simulate a successful login
    console.log('Login attempt with:', { email, password });
    
    // In the future, this is where we'll call the backend API.
    alert('Login successful! Redirecting to the chat...');
    router.push('/chat');
  };

  return (
    <div className="flex flex-col min-h-screen bg-gray-100">
      {/* Header */}
      <header className="flex items-center justify-between p-4 bg-yellow-400 text-gray-800">
        <Link href="/" className="text-xl font-bold">LOGO</Link>
        <Link href="/" className="p-2 rounded-full hover:bg-yellow-500 transition-colors">
          <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </Link>
      </header>

      {/* Main container that centers the card */}
      <main className="flex-grow flex items-center justify-center p-4">
        {/* The card with the two-column grid layout */}
        <div className="w-full max-w-4xl bg-white shadow-md rounded-lg grid grid-cols-1 md:grid-cols-2 overflow-hidden">
          
          {/* Left Column: The Form */}
          <div className="p-8">
            <h1 className="text-2xl font-bold text-center mb-6 text-gray-800">
              Sign In to Your Account
            </h1>
            
            <form className="space-y-4" onSubmit={handleSubmit}>
              <div>
                <label htmlFor="email" className="block text-sm font-medium text-gray-700">E-mail</label>
                <input
                  type="email"
                  id="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-yellow-500 focus:border-yellow-500"
                  placeholder="john.doe@example.com"
                />
              </div>

              <div>
                <label htmlFor="password" className="block text-sm font-medium text-gray-700">Password</label>
                <input
                  type="password"
                  id="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-yellow-500 focus:border-yellow-500"
                  placeholder="******"
                />
              </div>
              
              {/* Error message container */}
              <div className="h-5 text-center">
                {error && (
                  <p className="text-sm text-red-500">{error}</p>
                )}
              </div>

              <button
                type="submit"
                className="w-full bg-gray-800 text-white font-bold py-3 px-4 rounded-lg hover:bg-gray-900 transition-colors"
              >
                Login
              </button>
            </form>
          </div>
          
          {/* Right Column: The Image Placeholder */}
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