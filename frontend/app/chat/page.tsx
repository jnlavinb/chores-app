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
  const messages = useMessageStore((state) => state.messages);
  const quickReplies = useMessageStore((state) => state.quickReplies);
  const handleSendMessage = useMessageStore((state) => state.handleSendMessage);
  const initializeMessages = useMessageStore((state) => state.initializeMessages);

  const chatEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    initializeSession(router);
  }, [initializeSession, router]); 

  useEffect(() => {
    if (!isLoading && currentUser && messages.length === 0) {
      sendMessage("").then((response) => {
        if (response) {
          initializeMessages(response.response);
        }
      });
    }
  }, [isLoading, currentUser, messages.length, initializeMessages]);
  
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (inputValue.trim() === '') return;
    handleSendMessage(inputValue);
    setInputValue('');
  };

  // -- FUNCION PARA MANEJAR CLICK EN BOTONES ---
  const handleQuickReplyClick = (reply: string) => {
    handleSendMessage(reply);
  };

  // --- LÓGICA DE RENDERIZADO ---
  if (isLoading) {
    return <p className="text-center p-8">Loading...</p>;
  }

  if (!currentUser) {
    return null;
  }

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
        {quickReplies.length > 0 && (
          <div className="flex justify-center gap-2 flex-wrap mb-4">
            {quickReplies.map((reply, index) => (
              <button
                key={index}
                onClick={() => handleQuickReplyClick(reply)}
                className="px-4 py-2 bg-gray-200 text-gray-800 font-semibold rounded-full hover:bg-gray-300 transition-colors"
              >
                {reply}
              </button>
            ))}
          </div>
        )}
        <form className="flex gap-4" onSubmit={handleSubmit}>
          <input
            type="text"
            className="flex-grow px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-yellow-500 disabled:bg-gray-100"
            placeholder={quickReplies.length > 0 ? 'Select an option above' : 'Type your message...'}
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            disabled={quickReplies.length > 0} 
          />
          <button
            type="submit"
            className="bg-gray-800 text-white font-bold px-6 py-2 rounded-full hover:bg-gray-900 transition-colors disabled:bg-gray-400"
            disabled={quickReplies.length > 0}
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
