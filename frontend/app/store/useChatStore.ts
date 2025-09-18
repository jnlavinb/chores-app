// frontend/app/store/useChatStore.ts

import { create } from 'zustand';
import { User } from '../models/family';
import {
  logout,
  getCurrentUser,
  sendMessage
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
      set({ isLoading: true, messages: [] });
      const user = await getCurrentUser();
      set({ currentUser: user });
      
      const initialResponse = await sendMessage(""); 
      const initialMessage: Message = { text: initialResponse.response, sender: 'agent' };
      set({ messages: [initialMessage] });

    } catch (error) {
      console.error(error);
      router.push('/login');
    } finally {
      set({ isLoading: false });
    }
  },

  handleSendMessage: async (inputValue) => {
    if (inputValue.trim() === '') return;

    if (!get().currentUser) {
      const errorMessage: Message = { text: "Error: No se ha podido autenticar. Por favor, refresca la página.", sender: 'agent' };
      set(state => ({ messages: [...state.messages, errorMessage] }));
      return;
    }

    const userMessage: Message = { text: inputValue, sender: 'user' };
    set(state => ({ messages: [...state.messages, userMessage] }));
    
    try {
        const data = await sendMessage(inputValue);
        const agentMessage: Message = { text: data.response, sender: 'agent' };
        set(state => ({ messages: [...state.messages, agentMessage] }));
    } catch (error: any) {
        const errorMessage: Message = { text: `Error: ${error.message || "Could not connect to the assistant."}`, sender: 'agent' };
        set(state => ({ messages: [...state.messages, errorMessage] }));
    }
  },
  
  handleLogout: async (router) => {
    try {
      await logout();
      router.push('/');
    } catch (error) {
      console.error("Logout failed", error);
    }
  },
}));