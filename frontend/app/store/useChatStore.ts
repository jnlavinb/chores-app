// frontend/app/store/useChatStore.ts
import { create } from 'zustand';
import { User } from '../models/family';
import { Chore } from '@/app/models/chore';
import {
  getTodayBriefing,
  updateChore,
  createChore,
  getChores,
  logout,
  getCurrentUser
} from '../services/api';

interface Message {
  text: string;
  sender: 'agent' | 'user';
}

type ConversationState = 'idle' | 'awaiting_email' | 'awaiting_postpone_confirm';

interface ChatState {
  isLoading: boolean;
  currentUser: User | null;
  messages: Message[];
  pendingChores: Chore[];
  conversationState: ConversationState;
  pendingMemberName: string | null;
  choreToPostpone: Chore | null;
  initialize: (router: any) => Promise<void>;
  handleSendMessage: (inputValue: string) => Promise<void>;
  handleLogout: (router: any) => Promise<void>;
  fetchAndUpdateChores: () => Promise<void>;
}

export const useChatStore = create<ChatState>((set, get) => ({
  isLoading: true,
  currentUser: null,
  messages: [],
  pendingChores: [],
  conversationState: 'idle',
  pendingMemberName: null,
  choreToPostpone: null,

  fetchAndUpdateChores: async () => {
    const allChores = await getChores();
    set({ pendingChores: allChores.filter(c => c.status === 'pending') });
  },

  initialize: async (router) => {
    try {
      set({ isLoading: true });
      const user = await getCurrentUser();
      const todayChores = await getTodayBriefing();
      
      await get().fetchAndUpdateChores();

      set({ currentUser: user });

      if (todayChores.length > 0) {
        const choreText = todayChores.map(c => `- ${c.description}`).join('\n');
        set({
          messages: [{ text: `Good morning, ${user.name}! Here are your main tasks for today:\n${choreText}`, sender: 'agent' }]
        });
      } else {
        set({
          messages: [{ text: `Welcome, ${user.name}! How can we organize your home today?`, sender: 'agent' }]
        });
      }
    } catch (error) {
      console.error(error);
      router.push('/login');
    } finally {
      set({ isLoading: false });
    }
  },

  handleSendMessage: async (inputValue) => {
    const { messages, fetchAndUpdateChores } = get(); // Añadimos fetchAndUpdateChores
    if (inputValue.trim() === '') return;

    const userMessage: Message = { text: inputValue, sender: 'user' };
    set({ messages: [...messages, userMessage] });

    try {
      // La llamada al API ahora debe incluir las credenciales (cookies)
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include', // <-- AÑADIDO IMPORTANTE para la autenticación
        body: JSON.stringify({ message: inputValue }),
      });
      if (!response.ok) throw new Error('Failed to get reply from agent.');

      const data = await response.json();
      
      // Cambiamos data.reply por data.response para coincidir con el backend
      const agentMessage: Message = { text: data.response, sender: 'agent' };
      set(state => ({ messages: [...state.messages, agentMessage] }));
      
      // Usamos la nueva clave aquí también
      if (data.response.includes("completada") || data.response.includes("añadido")) {
          fetchAndUpdateChores();
      }

    } catch (error) {
      const errorMessage: Message = { text: "Sorry, I'm having trouble connecting. Please try again.", sender: 'agent' };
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