// frontend/app/chat/page.tsx
'use client';

import { useEffect, useState, useRef, FormEvent } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { useAuthStore } from '../store/useAuthStore';
import { useMessageStore } from '../store/useMessageStore';
import { sendMessage } from '../services/api';
import type { ReplyOption } from '../services/api';

interface ReplyOptionsComponentProps {
  options: ReplyOption;
  onOptionClick: (label: string, value: string) => void;
  onMultiSelectSubmit: (payload: { selected_days: string[] }) => void;
}

const ReplyOptionsComponent: React.FC<ReplyOptionsComponentProps> = ({ options, onOptionClick, onMultiSelectSubmit }) => {
  const [selected, setSelected] = useState<Set<string>>(new Set());

  const handleToggle = (value: string) => {
    setSelected(prev => {
      const newSet = new Set(prev);
      if (newSet.has(value)) newSet.delete(value);
      else newSet.add(value);
      return newSet;
    });
  };

  if (options.type === 'buttons') {
    return (
      <div className="flex flex-wrap gap-2 justify-start mt-2">
        {options.payload.options.map((opt) => (
          <button
            key={opt.value}
            onClick={() => onOptionClick(opt.label, opt.value)}
            className="px-4 py-2 bg-gray-700 text-white rounded-lg hover:bg-gray-600 transition-colors text-sm"
          >
            {opt.label}
          </button>
        ))}
      </div>
    );
  }

  if (options.type === 'multiselect') {
    return (
      <div className="flex flex-col items-start gap-2 mt-2 p-3 border border-gray-200 rounded-lg bg-gray-50">
        <p className="font-semibold text-gray-700 text-sm mb-2">{options.label}</p>
        <div className="flex flex-wrap gap-2">
          {options.payload.options.map((opt) => (
            <button
              key={opt.value}
              onClick={() => handleToggle(opt.value)}
              className={`px-3 py-1.5 rounded-full transition-colors text-sm ${
                selected.has(opt.value)
                  ? 'bg-yellow-400 text-gray-800 font-bold ring-2 ring-yellow-500'
                  : 'bg-white text-gray-700 hover:bg-gray-100 border'
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
        <button
          onClick={() => onMultiSelectSubmit({ selected_days: Array.from(selected) })}
          disabled={selected.size === 0}
          className="mt-3 px-5 py-2 bg-gray-800 text-white font-bold rounded-lg hover:bg-gray-900 disabled:bg-gray-400 transition-colors text-sm"
        >
          Confirmar Días
        </button>
      </div>
    );
  }

  return null;
};

export default function ChatPage() {
  const router = useRouter();
  const [inputValue, setInputValue] = useState('');
  
  const { currentUser, isLoading, initializeSession, handleLogout } = useAuthStore();
  const { messages, handleSendMessage, initializeMessages, isAwaitingButtonInput, addMessage } = useMessageStore();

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
    if (inputValue.trim() === '' || isAwaitingButtonInput) return;
    handleSendMessage(inputValue);
    setInputValue('');
  };

  const handleButtonClick = (label: string, value: string) => {
    addMessage(label, 'user');
    handleSendMessage(value); 
  }

  const handleMultiSelectSubmit = (payload: { selected_days: string[] }) => {
    const dayLabels = payload.selected_days.map(dayIndex => {
        const days = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"];
        return days[parseInt(dayIndex)];
    }).join(', ');
    
    addMessage(`Días seleccionados: ${dayLabels || 'Ninguno'}`, 'user');
    // Enviamos el payload como un string JSON
    handleSendMessage(JSON.stringify(payload));
  }
  if (isLoading) {
    return <div className="flex items-center justify-center h-screen">Cargando...</div>;
  }

  if (!currentUser) {
    return null;
  }

  return (
    <div className="flex flex-col h-screen bg-white">
      <header className="flex items-center justify-between p-4 bg-yellow-400 text-gray-800">
        <Link href="/" className="text-xl font-bold">LOGO</Link>
        <div className="flex items-center gap-4">
          <span className="font-medium">¡Hola, {currentUser.name}!</span>
          <button 
            onClick={() => handleLogout(router)}
            className="flex items-center gap-2 px-4 py-2 rounded-md hover:bg-yellow-500 transition-colors"
          >
            <span>Salir</span>
          </button>
        </div>
      </header>
      
      <main className="flex-grow p-6 overflow-y-auto">
        <div className="flex flex-col gap-4">
          {messages.map((msg, index) => (
            <div key={msg.timestamp} className={`flex flex-col ${msg.sender === 'user' ? 'items-end' : 'items-start'}`}>
              <div className={`max-w-xs md:max-w-md lg:max-w-lg px-4 py-2 rounded-2xl break-words whitespace-pre-wrap ${
                  msg.sender === 'user' ? 'bg-blue-500 text-white' : 'bg-gray-200 text-gray-800'
                }`}
              >
                {msg.text}
              </div>
              {msg.sender === 'agent' && msg.replyOptions && index === messages.length - 1 && (
                  <ReplyOptionsComponent 
                    options={msg.replyOptions}
                    onOptionClick={handleButtonClick}
                    onMultiSelectSubmit={handleMultiSelectSubmit}
                  />
              )}
            </div>
          ))}
          <div ref={chatEndRef} />
        </div>
      </main>

      <footer className="p-4 bg-white border-t border-gray-200">
        <form className="flex gap-4" onSubmit={handleSubmit}>
          <input
            type="text"
            className="flex-grow px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-yellow-500 disabled:bg-gray-100"
            placeholder={isAwaitingButtonInput ? "Por favor, usa los botones de arriba" : "Escribe tu mensaje..."}
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            disabled={isAwaitingButtonInput}
          />
          <button
            type="submit"
            className="bg-gray-800 text-white font-bold px-6 py-2 rounded-full hover:bg-gray-900 transition-colors disabled:bg-gray-400"
            disabled={isAwaitingButtonInput}
          >
            Enviar
          </button>
        </form>
      </footer>
    </div>
  );
}