import { create } from 'zustand';
import { sendMessage } from '../services/api';
import { useAuthStore } from './useAuthStore';

interface Message {
  text: string;
  sender: 'agent' | 'user';
  timestamp: number;
}

interface MessageState {
  messages: Message[];
  addMessage: (text: string, sender: 'agent' | 'user') => void;
  handleSendMessage: (inputValue: string) => Promise<void>;
  initializeMessages: (initialMessage: string) => void;
}

export const useMessageStore = create<MessageState>((set, get) => ({
  messages: [],

  addMessage: (text, sender) => {
    const newMessage: Message = { text, sender, timestamp: Date.now() };
    set(state => ({ messages: [...state.messages, newMessage] }));
  },

  initializeMessages: (initialMessage) => {
    // Solo añade el mensaje inicial si no hay mensajes
    if (get().messages.length === 0) {
      get().addMessage(initialMessage, 'agent');
    }
  },

  handleSendMessage: async (inputValue) => {
    if (inputValue.trim() === '') return;

    // Añadir el mensaje del usuario inmediatamente
    get().addMessage(inputValue, 'user');

    try {
      // Verificar que el usuario esté autenticado antes de enviar
      const isAuthenticated = useAuthStore.getState().currentUser;
      if (!isAuthenticated) {
        throw new Error("User is not authenticated.");
      }

      const data = await sendMessage(inputValue);
      get().addMessage(data.response, 'agent');
    } catch (error: any) {
      console.error("Failed to send message:", error);
      const errorMessage = error.message || "I'm having trouble connecting. Please try again.";
      get().addMessage(errorMessage, 'agent');
    }
  },
}));