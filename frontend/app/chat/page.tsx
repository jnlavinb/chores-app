// app/chat/page.tsx
"use client";

import { useState, useRef, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';

interface Message {
  text: string;
  sender: 'agent' | 'user';
}

export default function ChatPage() {
  const router = useRouter();
  const [isLoading, setIsLoading] = useState(true); // 1. Empezamos en estado de carga

  // --- Lógica de Protección de Ruta (Mejorada) ---
  useEffect(() => {
    const token = localStorage.getItem('accessToken');
    if (!token) {
      // Si no hay token, redirige al login
      router.push('/login');
    } else {
      // Si hay un token, dejamos de cargar y permitimos que la página se renderice
      setIsLoading(false); // 2. El usuario está autenticado, dejamos de cargar
    }
  }, [router]);

  const [messages, setMessages] = useState<Message[]>([
    { text: 'Hello! I am your personal assistant. How can we organize your home today?', sender: 'agent' },
  ]);
  const [inputValue, setInputValue] = useState('');
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!isLoading) { // Solo hacemos scroll si no estamos cargando
      chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isLoading]);

  const handleSendMessage = (event: React.FormEvent) => {
    event.preventDefault();
    if (inputValue.trim() === '') return;
    const userMessage: Message = { text: inputValue, sender: 'user' };
    setMessages([...messages, userMessage]);
    setInputValue('');
  };

  const handleLogout = () => {
    localStorage.removeItem('accessToken');
    router.push('/');
  };

  // 3. Mientras isLoading es true, no renderizamos nada (o un spinner)
  if (isLoading) {
    return null; // O podrías poner un componente de carga: <p>Loading...</p>
  }

  // 4. Si no estamos cargando, significa que el usuario está autenticado y podemos mostrar el chat
  return (
    <div className="flex flex-col h-full bg-white">
      <header className="flex items-center justify-between p-4 bg-yellow-400 text-gray-800">
        <Link href="/" className="text-xl font-bold">LOGO</Link>
        <button 
          onClick={handleLogout}
          className="flex items-center gap-2 px-4 py-2 rounded-md hover:bg-yellow-500 transition-colors"
        >
          <span>Logout</span>
        </button>
      </header>
      
      <main className="flex-grow p-6 overflow-y-auto">
        <div className="flex flex-col gap-4">
          {messages.map((msg, index) => (
            <div key={index} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
              <p className={`max-w-xs md:max-w-md lg:max-w-lg px-4 py-2 rounded-2xl break-words ${
                  msg.sender === 'user'
                    ? 'bg-blue-500 text-white'
                    : 'bg-gray-200 text-gray-800'
                }`}
              >
                {msg.text}
              </p>
            </div>
          ))}
          <div ref={chatEndRef} />
        </div>
      </main>

      <div className="p-4 bg-white border-t border-gray-200">
        <form className="flex gap-4" onSubmit={handleSendMessage}>
          <input
            type="text"
            className="flex-grow px-4 py-2 border border-gray-300 rounded-full focus:outline-none focus:ring-2 focus:ring-yellow-500"
            placeholder="Type your message..."
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
          />
          <button
            type="submit"
            className="bg-gray-800 text-white font-bold px-6 py-2 rounded-full hover:bg-gray-900 transition-colors"
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}