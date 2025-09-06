// frontend/app/store/useChatStore.ts
import { create } from 'zustand';
import { User } from '../models/family';
// import { Chore } from '@/app/models/chore'; // Ya no se necesita aquí
import {
  // --- START: CORRECCIÓN ---
  // Eliminamos las importaciones que ya no se usan en la inicialización
  // getFamily, 
  // getTodayBriefing,
  // getChores,
  // --- END: CORRECCIÓN ---
  logout,
  getCurrentUser
} from '../services/api';

interface Message {
  text: string;
  sender: 'agent' | 'user';
}

interface ChatState {
  isLoading: boolean;
  currentUser: User | null;
  messages: Message[];
  initialize: (router: any) => Promise<void>;
  handleSendMessage: (inputValue: string) => Promise<void>;
  handleLogout: (router: any) => Promise<void>;
}

export const useChatStore = create<ChatState>((set, get) => ({
  isLoading: true,
  currentUser: null,
  messages: [],

  initialize: async (router) => {
    try {
      set({ isLoading: true });
      const user = await getCurrentUser();
      set({ currentUser: user });

      // La lógica de Onboarding ahora controla el primer mensaje.
      // Ya no necesitamos getFamily o getTodayBriefing aquí.
      if (user.onboarding_step === 'description_pending') {
        set({
          messages: [{ 
            text: `¡Bienvenido, ${user.name}! Soy tu asistente personal para el hogar. Para empezar, ¿podrías describirme brevemente tu casa? (ej. "Es un apartamento de 2 habitaciones y tenemos un perro")`, 
            sender: 'agent' 
          }],
        });
      } else {
        // Si el onboarding está completo, muestra un saludo genérico.
        // La lógica del "briefing diario" se puede mover a otro lugar si es necesario.
        set({ messages: [{ text: `¡Hola de nuevo, ${user.name}! ¿Cómo podemos organizar tu hogar hoy?`, sender: 'agent' }] });
      }
    } catch (error) {
      console.error(error);
      router.push('/login');
    } finally {
      set({ isLoading: false });
    }
  },

  handleSendMessage: async (inputValue) => {
    const { messages } = get();
    if (inputValue.trim() === '') return;

    const userMessage: Message = { text: inputValue, sender: 'user' };
    set({ messages: [...messages, userMessage] });

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({ message: inputValue }),
      });

      if (!response.ok) {
        throw new Error('Failed to get reply from agent.');
      }

      const data = await response.json();
      const agentMessage: Message = { text: data.response, sender: 'agent' };
      set(state => ({ messages: [...state.messages, agentMessage] }));
      
    } catch (error) {
      console.error(error);
      const errorMessage: Message = { text: "Lo siento, estoy teniendo problemas para conectarme. Por favor, inténtalo de nuevo.", sender: 'agent' };
      set(state => ({ messages: [...state.messages, errorMessage] }));
    }
  },
  
  handleLogout: async (router) => {
    try {
      await logout();
      router.push('/');
    } catch (error) {
      console.error("Logout failed", error);
      router.push('/');
    }
  },
}));