// frontend/app/store/useChatStore.ts

import { create } from 'zustand';
import { User, Family } from '../models/family';
import {
  getFamily,
  getTodayBriefing,
  logout,
  getCurrentUser,
  postChatMessage
} from '../services/api';

interface Message {
  text: string;
  sender: 'agent' | 'user';
}

type ConversationState = 'idle' | 'awaiting_email' | 'awaiting_postpone_confirm';

// Interfaz del estado ahora mucho más limpia
interface ChatState {
  isLoading: boolean;
  currentUser: User | null;
  family: Family | null;
  messages: Message[];
  conversationState: ConversationState;
  context: Record<string, any>;
  initialize: (router: any) => Promise<void>;
  handleSendMessage: (inputValue: string) => Promise<void>;
  handleLogout: (router: any) => Promise<void>;
}

export const useChatStore = create<ChatState>((set, get) => ({
  isLoading: true,
  currentUser: null,
  family: null,
  messages: [],
  conversationState: 'idle',
  context: {},

  initialize: async (router) => {
    try {
      set({ isLoading: true });
      const user = await getCurrentUser();
      const familyData = await getFamily(user.family_id);
      const todayChores = await getTodayBriefing();
      
      set({ currentUser: user, family: familyData });

      // La lógica de Onboarding se maneja aquí, ya que es un estado inicial
      if (!familyData.description) {
        set({
          messages: [{ text: `¡Bienvenido, ${user.name}! Soy tu asistente personal. Para empezar, ¿podrías describir brevemente tu hogar?`, sender: 'agent' }],
        });
      } else if (todayChores.length > 0) {
        const choreText = todayChores.map(c => `- ${c.description}`).join('\n');
        set({
          messages: [{ text: `¡Buenos días, ${user.name}! Tus tareas clave para hoy son:\n${choreText}`, sender: 'agent' }]
        });
      } else {
        set({
          messages: [{ text: `¡Hola, ${user.name}! ¿Cómo podemos organizar tu hogar hoy?`, sender: 'agent' }]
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
    if (inputValue.trim() === '') return;

    const { conversationState, context } = get();
    const userMessage: Message = { text: inputValue, sender: 'user' };
    set(state => ({ messages: [...state.messages, userMessage] }));

    try {
      // La llamada a la función ahora usa 'conversation_state' implícitamente
      const agentResponse = await postChatMessage(inputValue, conversationState, context);
      
      const agentMessage: Message = { text: agentResponse.text, sender: 'agent' };
      
      set(state => ({ 
        messages: [...state.messages, agentMessage],
        // Aquí leemos 'next_state' en snake_case
        conversationState: (agentResponse.next_state as ConversationState) || 'idle', // <--- CORREGIDO
        context: agentResponse.context || {}
      }));

    } catch (error) {
      console.error("Failed to get chat response:", error);
      const errorMessage: Message = { text: "Lo siento, tuve un problema para conectar. Inténtalo de nuevo.", sender: 'agent' };
      set(state => ({ messages: [...state.messages, errorMessage] }));
    }
  },
  
  handleLogout: async (router) => {
    try {
      await logout();
      router.push('/');
    } catch (error) {
      console.error("El cierre de sesión falló", error);
      router.push('/');
    }
  },
}));