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
  sendMessageToChat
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
      const todayChores = await getTodayBriefing();
      
      await get().fetchAndUpdateChores();

      set({
        currentUser: user,
        family: familyData,
      });

      if (!familyData.description) {
        set({
          messages: [{ text: `Welcome, ${user.name}! I'm your personal assistant. To get started, could you briefly describe your home?`, sender: 'agent' }],
          onboardingStep: 'description'
        });
      } else if (todayChores.length > 0) {
        const choreText = todayChores.map(c => `- ${c.description}`).join('\n');
        set({
          messages: [{ text: `Good morning, ${user.name}! Here are your main tasks for today:\n${choreText}`, sender: 'agent' }]
        });
      } else {
        set({
          messages: [{ text: 'Hello! How can we organize your home today?', sender: 'agent' }]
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
    const { messages } = get();
    if (inputValue.trim() === '') return;

    // 1. Añade el mensaje del usuario a la UI inmediatamente
    const userMessage: Message = { text: inputValue, sender: 'user' };
    set({ messages: [...messages, userMessage] });

    try {
      // 2. Llama al nuevo endpoint del backend
      const agentReplyText = await sendMessageToChat(inputValue);

      // 3. Crea el mensaje del agente con la respuesta del backend
      const agentMessage: Message = { text: agentReplyText, sender: 'agent' };

      // 4. Actualiza la UI con la respuesta del agente
      set(state => ({ messages: [...state.messages, agentMessage] }));

    } catch (error) {
      // 5. Maneja cualquier error de la API
      console.error("Failed to send message:", error);
      const errorMessage: Message = { 
        text: "Sorry, I couldn't get a response. Please try again.", 
        sender: 'agent' 
      };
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

