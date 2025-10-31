// frontend/app/chat/page.tsx
'use client';

import { useEffect, useState, useRef, FormEvent } from 'react';
import { useRouter } from 'next/navigation';
import { useAuthStore } from '../store/useAuthStore';
import { useMessageStore } from '../store/useMessageStore';
import { sendMessage } from '../services/api';
import type { ReplyOption } from '../services/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { CalendarClock } from 'lucide-react';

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
          <Button
            key={opt.value}
            onClick={() => onOptionClick(opt.label, opt.value)}
            variant="secondary"
            size="sm"
            className="text-sm"
          >
            {opt.label}
          </Button>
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
            <Button
              key={opt.value}
              onClick={() => handleToggle(opt.value)}
              variant={selected.has(opt.value) ? "default" : "outline"}
              size="sm"
              className="text-sm"
            >
              {opt.label}
            </Button>
          ))}
        </div>
        <Button
          onClick={() => onMultiSelectSubmit({ selected_days: Array.from(selected) })}
          disabled={selected.size === 0}
          className="mt-3"
          size="sm"
        >
          Confirmar Días
        </Button>
      </div>
    );
  }

  return null;
};

export default function ChatPage() {
  const router = useRouter();
  const [inputValue, setInputValue] = useState('');
  
  const { currentUser, isLoading, initializeSession } = useAuthStore();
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
    
    // 🆕 HU-43: Detectar comando /planificar
    if (inputValue.trim().toLowerCase() === '/planificar') {
      handleSendMessage('planificar tareas semanales');
      setInputValue('');
      return;
    }
    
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
    handleSendMessage(JSON.stringify(payload));
  }

  // 🆕 HU-43: Verificar si hay planificación pendiente
  const hasPendingPlanning = currentUser && !currentUser.weekly_planning_completed;

  if (isLoading) {
    return <div className="flex items-center justify-center h-screen">Cargando...</div>;
  }

  if (!currentUser) {
    return null;
  }

  return (
    <div className="flex flex-col h-full bg-white">      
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
          {/* 🆕 HU-43: Badge de Planificación Pendiente (Opción A) */}
          {hasPendingPlanning && (
            <div className="mb-3 flex items-center gap-2 px-3 py-2 bg-blue-50 border border-blue-200 rounded-lg">
              <CalendarClock className="h-4 w-4 text-[#0A3D62]" />
              <span className="text-sm text-[#0A3D62] font-medium flex-1">
                📅 Weekly planning pending
              </span>
              <span className="text-xs text-gray-600 bg-white px-2 py-1 rounded border border-gray-300">
                Type <code className="font-mono font-semibold">/planificar</code> to start
              </span>
            </div>
          )}

          <form className="flex gap-4" onSubmit={handleSubmit}>
              <Input
                  type="text"
                  className="flex-grow disabled:bg-gray-100"
                  placeholder={isAwaitingButtonInput ? "Por favor, usa los botones de arriba" : "Escribe tu mensaje..."}
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  disabled={isAwaitingButtonInput}
                  onKeyPress={(e) => e.key === 'Enter' && !isAwaitingButtonInput && handleSubmit(e as any)}
              />
              <Button
                  type="submit"
                  className="font-bold"
                  disabled={isAwaitingButtonInput}
              >
                  Enviar
              </Button>
          </form>
      </footer>
    </div>
  );
}