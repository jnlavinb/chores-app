// frontend/app/store/useChatStore.ts
import { create } from 'zustand';
import { User, Family } from '../models/family';
import { Chore } from '../models/chore';
import {
  getFamily,
  updateFamilyDescription,
  addFamilyMembers,
  getTodayBriefing,
  updateChore,
  createChore,
  getChores,
  logout,
  getCurrentUser,
  postChatMessage
} from '../services/api';

interface Message {
  text: string;
  sender: 'agent' | 'user';
}

type OnboardingStep = 'description' | 'members' | 'done';
type ConversationState = 'idle' | 'awaiting_email' | 'awaiting_postpone_confirm';

interface ChatState {
  isLoading: boolean;
  currentUser: User | null;
  family: Family | null;
  messages: Message[];
  onboardingStep: OnboardingStep;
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
  family: null,
  messages: [],
  onboardingStep: 'done',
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
      const familyData = await getFamily(user.family_id);
      
      // AC: Llamar al servicio getTodayBriefing
      const todayChores = await getTodayBriefing();
      
      await get().fetchAndUpdateChores();

      set({
        currentUser: user,
        family: familyData,
      });

      // Lógica de Onboarding (traducida)
      if (!familyData.description) {
        set({
          messages: [{ text: `¡Bienvenido, ${user.name}! Soy tu asistente personal. Para empezar, ¿podrías describir brevemente tu hogar?`, sender: 'agent' }],
          onboardingStep: 'description'
        });
      // AC: Mostrar briefing si hay tareas
      } else if (todayChores.length > 0) {
        const choreText = todayChores.map(c => `- ${c.description}`).join('\n');
        set({
          messages: [{ text: `¡Buenos días, ${user.name}! Tus tareas clave para hoy son:\n${choreText}`, sender: 'agent' }]
        });
      // AC: Saludo genérico si no hay tareas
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

    // 1. Añade el mensaje del usuario inmediatamente a la UI
    const userMessage: Message = { text: inputValue, sender: 'user' };
    set(state => ({ messages: [...state.messages, userMessage] }));

    try {
      // 2. Envía el mensaje al backend
      const agentResponse = await postChatMessage(inputValue);
      
      // 3. Añade la respuesta del agente a la UI
      const agentMessage: Message = { text: agentResponse.text, sender: 'agent' };
      set(state => ({ messages: [...state.messages, agentMessage] }));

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

