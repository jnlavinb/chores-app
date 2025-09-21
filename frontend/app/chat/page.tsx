// frontend/app/chat/page.tsx (Versión Final y Corregida)
'use client';

import { useEffect, useState, useRef, FormEvent } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { useAuthStore } from '../store/useAuthStore';
import { useMessageStore } from '../store/useMessageStore';
import { sendMessage } from '../services/api';

export default function ChatPage() {
  const router = useRouter();
  const [inputValue, setInputValue] = useState('');
  
  // Obtenemos los estados y acciones de nuestros stores
  const { currentUser, isLoading, initializeSession, handleLogout } = useAuthStore();
  const { messages, handleSendMessage, initializeMessages } = useMessageStore();

  const chatEndRef = useRef<HTMLDivElement | null>(null);

  // --- LÓGICA DE INICIALIZACIÓN CORREGIDA ---
  // Este es el único useEffect que necesitamos para la inicialización.
  useEffect(() => {
    // La función initializeSession ahora se encarga de todo:
    // verificar el usuario, manejar el estado de carga y redirigir si es necesario.
    initializeSession(router);
  }, [initializeSession, router]); // Se ejecuta una vez al montar el componente

  // Este useEffect se encarga de pedir el primer mensaje del agente,
  // PERO solo después de que la carga haya terminado y tengamos un usuario.
  useEffect(() => {
    if (!isLoading && currentUser && messages.length === 0) {
      sendMessage("").then((response) => {
        if (response) {
          initializeMessages(response.response);
        }
      });
    }
  }, [isLoading, currentUser, messages.length, initializeMessages]);
  
  // Este useEffect se encarga de hacer scroll hacia abajo cuando llegan mensajes.
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (inputValue.trim() === '') return;
    handleSendMessage(inputValue);
    setInputValue('');
  };

  // --- LÓGICA DE RENDERIZADO ---
  // Si isLoading es true, mostramos "Loading...". 
  // Nuestro useAuthStore corregido ahora garantiza que isLoading se ponga en 'false'
  if (isLoading) {
    return <p className="text-center p-8">Loading...</p>;
  }

  // Si no estamos cargando y NO hay usuario, significa que la redirección está en curso.
  // Renderizar null evita cualquier parpadeo o error.
  if (!currentUser) {
    return null;
  }

  // Si llegamos aquí, la carga terminó y tenemos un usuario válido.
  return (
    <div className="flex flex-col h-screen bg-white">
      <header className="flex items-center justify-between p-4 bg-yellow-400 text-gray-800">
        <Link href="/" className="text-xl font-bold">LOGO</Link>
        <div className="flex items-center gap-4">
          <span className="font-medium">Welcome, {currentUser.name}!</span>
          <button 
            onClick={() => handleLogout(router)}
            className="flex items-center gap-2 px-4 py-2 rounded-md hover:bg-yellow-500 transition-colors"
          >
            <span>Logout</span>
          </button>
        </div>
      </header>
      
      <main className="flex-grow p-6 overflow-y-auto">
        <div className="flex flex-col gap-4">
          {messages.map((msg) => (
            <div key={msg.timestamp} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
              <p className={`max-w-xs md:max-w-md lg:max-w-lg px-4 py-2 rounded-2xl break-words whitespace-pre-wrap ${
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
        <form className="flex gap-4" onSubmit={handleSubmit}>
          <input
            type="text"
            className="flex-grow px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-yellow-500"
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