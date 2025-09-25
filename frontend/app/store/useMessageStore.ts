import { create } from 'zustand';
import { sendMessage } from '../services/api';
import { useAuthStore } from './useAuthStore';

interface Message {
  text: string;
  sender: 'agent' | 'user';
  timestamp: number;
}

const initialState = {
  messages: [],
  quickReplies: [],
};

interface MessageState {
  messages: Message[];
  quickReplies: string[];
  addMessage: (text: string, sender: 'agent' | 'user') => void;
  setQuickReplies: (replies: string[]) => void; 
  handleSendMessage: (inputValue: string) => Promise<void>;
  initializeMessages: (initialMessage: string) => void;
  resetMessages: () => void;
}

export const useMessageStore = create<MessageState>((set, get) => ({
  ...initialState,

  addMessage: (text, sender) => {
    const newMessage: Message = { text, sender, timestamp: Date.now() };
    set((state) => ({ 
      messages: [...state.messages, newMessage]
    }));
  },

  setQuickReplies: (replies) => {
    set({ quickReplies: replies });
  },

  initializeMessages: (initialMessage) => {
    if (get().messages.length === 0) {
      get().addMessage(initialMessage, 'agent');
    }
  },

  handleSendMessage: async (inputValue) => {
    if (inputValue.trim() === '') return;

    // 1. Añade el mensaje del usuario
    get().addMessage(inputValue, 'user');
    // 2. Limpia los botones inmediatamente
    get().setQuickReplies([]);

    try {
      const isAuthenticated = useAuthStore.getState().currentUser;
      if (!isAuthenticated) {
        throw new Error("User is not authenticated.");
      }

      const data = await sendMessage(inputValue);


      // --- LOG DE DEPURACIÓN ---
      // Imprimimos en la consola del navegador la data cruda que llega de la API.
      console.log('DEBUG: Datos recibidos de la API:', data);

      if (data) {
        // 3. Añade la respuesta del agente
        get().addMessage(data.response, 'agent');
        // 4. Establece los nuevos botones que vienen en la respuesta (si los hay)
        if (data.quick_replies) {
          get().setQuickReplies(data.quick_replies);
        }
      }

    } catch (error: any) {
      console.error("Failed to send message:", error);
      const errorMessage = error.message || "I'm having trouble connecting. Please try again.";
      get().addMessage(errorMessage, 'agent');
    }
  },
  
  resetMessages: () => {
    set(initialState);
  },
}));