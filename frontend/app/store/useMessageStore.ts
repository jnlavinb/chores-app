import { create } from 'zustand';
import { sendMessage } from '../services/api';
import { useAuthStore } from './useAuthStore';
import { useErrorStore } from './useErrorStore';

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

    get().addMessage(inputValue, 'user');

    try {
      const isAuthenticated = useAuthStore.getState().currentUser;
      if (!isAuthenticated) {
        throw new Error("User is not authenticated.");
      }

      const data = await sendMessage(inputValue);

      // --- 2. ESTA ES LA CORRECCIÓN ---
      // Solo añadimos el mensaje del agente si la llamada a la API fue exitosa (no devolvió null)
      if (data) {
        get().addMessage(data.response, 'agent');
      }
      // Si 'data' es null, nuestro servicio api.ts ya se encargó de mostrar el Toast de error.
      // No necesitamos hacer nada más aquí.

    } catch (error: any) {
      // Este bloque 'catch' ahora solo capturará errores que no son de la API,
      // como el de "User not authenticated."
      console.error("Error within handleSendMessage:", error);
      useErrorStore.getState().setError(error.message || 'An unexpected error occurred.');
    }
  },
}));