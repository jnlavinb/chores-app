// frontend/app/store/useChatStore.ts
import { create } from 'zustand';
import { User } from '../models/family';
import { Chore } from '../models/chore';
import {
  getTodayBriefing,
  getChores,
  logout,
  getCurrentUser,
  sendMessageToChat,
  getChatInit // <-- AÑADIR ESTA IMPORTACIÓN
} from '../services/api';

interface Message {
  text: string;
  sender: 'agent' | 'user';
}

// El estado del store es ahora mucho más simple
interface ChatState {
  isLoading: boolean;
  currentUser: User | null;
  messages: Message[];
  pendingChores: Chore[]; // Lo mantenemos por ahora para futuras funcionalidades
  initialize: (router: any) => Promise<void>;
  handleSendMessage: (inputValue: string) => Promise<void>;
  handleLogout: (router: any) => Promise<void>;
}

export const useChatStore = create<ChatState>((set, get) => ({
  isLoading: true,
  currentUser: null,
  messages: [],
  pendingChores: [],

  // La función de inicialización ahora solo obtiene el primer mensaje del backend
  initialize: async (router) => {
    try {
      set({ isLoading: true });
      const user = await getCurrentUser();
      const { initial_message } = await getChatInit();
      
      set({
        currentUser: user,
        messages: [{ text: initial_message, sender: 'agent' }],
      });
      
    } catch (error) {
      console.error(error);
      // Si falla la inicialización (ej: token inválido), redirige al login
      router.push('/login');
    } finally {
      set({ isLoading: false });
    }
  },

  // handleSendMessage ahora no tiene ninguna lógica de "if/else"
  handleSendMessage: async (inputValue) => {
    if (inputValue.trim() === '') return;

    const userMessage: Message = { text: inputValue, sender: 'user' };
    set(state => ({ messages: [...state.messages, userMessage] }));

    try {
      const agentReplyText = await sendMessageToChat(inputValue);
      const agentMessage: Message = { text: agentReplyText, sender: 'agent' };
      set(state => ({ messages: [...state.messages, agentMessage] }));
    } catch (error) {
      console.error("Failed to send message:", error);
      const errorMessage: Message = { text: "Sorry, I couldn't get a response.", sender: 'agent' };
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

