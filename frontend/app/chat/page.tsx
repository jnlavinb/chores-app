// frontend/app/chat/page.tsx
"use client";

import { useRef, useEffect, FormEvent, useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { useChatStore } from '../store/useChatStore';

export default function ChatPage() {
  const router = useRouter();
  const [inputValue, setInputValue] = useState('');
  const chatEndRef = useRef<HTMLDivElement>(null);

  // Get state and actions from the Zustand store
  const {
    isLoading,
    currentUser,
    messages,
    initialize,
    handleSendMessage,
    handleLogout
  } = useChatStore();

  useEffect(() => {
    initialize(router);
  }, [initialize, router]);

  useEffect(() => {
    if (!isLoading) {
      chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isLoading]);

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    handleSendMessage(inputValue);
    setInputValue('');
  };
  
  if (isLoading) {
    return <p className="text-center p-8">Loading...</p>;
  }

  return (
    <div className="flex flex-col h-full bg-white">
      <header className="flex items-center justify-between p-4 bg-yellow-400 text-gray-800">
        <Link href="/" className="text-xl font-bold">LOGO</Link>
        <div className="flex items-center gap-4">
          <span className="font-medium">Welcome, {currentUser?.name}!</span>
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
          {messages.map((msg, index) => (
            <div key={index} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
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