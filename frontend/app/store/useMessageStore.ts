// frontend/app/store/useMessageStore.ts
import { create } from 'zustand';
import { sendMessage, type ChatResponse, type ReplyOption } from '../services/api';
import { useAuthStore } from './useAuthStore';

export interface Message {
  text: string;
  sender: 'agent' | 'user';
  timestamp: number;
  replyOptions?: ReplyOption;
}

const initialState = {
  messages: [] as Message[],
  isAwaitingButtonInput: false,
};

export interface MessageState {
  messages: Message[];
  isAwaitingButtonInput: boolean;
  addMessage: (text: string, sender: 'agent' | 'user') => void;
  handleSendMessage: (inputValue: string, payload?: any) => Promise<void>;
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

  initializeMessages: (initialMessage) => {
    if (get().messages.length === 0) {
      get().addMessage(initialMessage, 'agent');
    }
  },

  handleSendMessage: async (inputValue: string, payload?: any) => {
    const messageToSend = payload ? JSON.stringify(payload) : inputValue;
    
    // Si no es un payload de botón y hay texto, añadirlo al chat
    if (!payload && inputValue.trim() !== '') {
        get().addMessage(inputValue, 'user');
    }
    
    set({ isAwaitingButtonInput: false });
    // Borra las opciones de botones de mensajes anteriores para que no se muestren de nuevo
    set(state => ({
        messages: state.messages.map(m => ({ ...m, replyOptions: undefined }))
    }));

    try {
      const isAuthenticated = useAuthStore.getState().currentUser;
      if (!isAuthenticated) throw new Error("User is not authenticated.");
      
      const data: ChatResponse | null = await sendMessage(messageToSend);

      if (data && data.response) {
        // Creamos el mensaje con sus opciones
        const agentMessage: Message = {
            text: data.response,
            sender: 'agent',
            timestamp: Date.now(),
            replyOptions: data.reply_options
        };
        // Lo añadimos al estado
        set(state => ({ messages: [...state.messages, agentMessage] }));

        if (data.reply_options) {
          set({ isAwaitingButtonInput: true });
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