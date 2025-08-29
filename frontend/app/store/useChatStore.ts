// frontend/app/store/useChatStore.ts
import { create } from 'zustand';
import { User, Family } from '../models/family';
import { Chore } from '../models/chore';
import {
  getFamily,
  updateFamilyDescription,
  addFamilyMembers,
  getTodayBriefing,
  updateChoreStatus,
  createChore,
  getChores,
  logout,
  getCurrentUser
} from '../services/api';

interface Message {
  text: string;
  sender: 'agent' | 'user';
}

// Add a new state to manage the multi-step invitation flow
type OnboardingStep = 'description' | 'members' | 'done';
type ConversationState = 'idle' | 'awaiting_email';

interface ChatState {
  // State
  isLoading: boolean;
  currentUser: User | null;
  family: Family | null;
  messages: Message[];
  onboardingStep: OnboardingStep;
  pendingChores: Chore[];
  // State for conversational context
  conversationState: ConversationState;
  pendingMemberName: string | null;


  // Actions
  initialize: (router: any) => Promise<void>;
  handleSendMessage: (inputValue: string) => Promise<void>;
  handleLogout: (router: any) => Promise<void>;
}

export const useChatStore = create<ChatState>((set, get) => ({
  // Initial State
  isLoading: true,
  currentUser: null,
  family: null,
  messages: [],
  onboardingStep: 'done',
  pendingChores: [],
  conversationState: 'idle',
  pendingMemberName: null,

  // --- ACTIONS ---

  initialize: async (router) => {
    try {
      set({ isLoading: true });
      const user = await getCurrentUser();
      const familyData = await getFamily(user.family_id);
      const allChores = await getChores();
      const todayChores = await getTodayBriefing();
      
      set({
        currentUser: user,
        family: familyData,
        pendingChores: allChores.filter(c => c.status === 'pending'),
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
    const { currentUser, family, onboardingStep, messages, conversationState, pendingMemberName } = get();
    if (inputValue.trim() === '' || !currentUser || !family) return;

    const userMessage: Message = { text: inputValue, sender: 'user' };
    set({ messages: [...messages, userMessage] });
    
    const lowercasedInput = inputValue.toLowerCase();
    
    // --- State-based conversation logic ---
    if (conversationState === 'awaiting_email' && pendingMemberName) {
        try {
            await addFamilyMembers(family.id, [{ name: pendingMemberName, email: inputValue }]);
            const agentMessage: Message = { text: `Done! I've sent an invitation to ${pendingMemberName}.`, sender: 'agent' };
            set({ messages: [...get().messages, agentMessage], conversationState: 'idle', pendingMemberName: null });
        } catch (error) {
            const errorMessage: Message = { text: "Sorry, I couldn't send the invitation. Please check the email and try again.", sender: 'agent' };
            set({ messages: [...get().messages, errorMessage], conversationState: 'idle', pendingMemberName: null });
        }
        return;
    }


    // --- Onboarding Logic ---
    if (onboardingStep === 'description') {
      try {
        const updatedFamily = await updateFamilyDescription(family.id, inputValue);
        set({ family: updatedFamily, onboardingStep: 'members' });
        const agentMessage: Message = { 
          text: "Great, thank you! Now, who are the members of your family? (You can list them separated by commas)", 
          sender: 'agent' 
        };
        set({ messages: [...get().messages, agentMessage] });
      } catch (error) {
        const errorMessage: Message = { text: "Sorry, I had trouble saving that. Please try again.", sender: 'agent' };
        set({ messages: [...get().messages, errorMessage] });
      }
      return;
    }

    if (onboardingStep === 'members') {
       const memberNames = inputValue.split(',').map((name: string) => name.trim()).filter((name: string) => name);
       const members = memberNames.map((name: string) => ({ name }));
       try {
         await addFamilyMembers(family.id, members);
         set({ onboardingStep: 'done' });
         const agentMessage: Message = { text: "Perfect! I've added everyone. How can I help you today?", sender: 'agent' };
         set({ messages: [...get().messages, agentMessage] });
       } catch (error) {
         const errorMessage: Message = { text: "Sorry, I had trouble adding them. Please try again.", sender: 'agent' };
         set({ messages: [...get().messages, errorMessage] });
       }
       return;
    }
    
    // --- Regular Chat Logic ---
    const inviteKeywords = ['invite', 'add'];
    if (inviteKeywords.some(keyword => lowercasedInput.startsWith(keyword))) {
        const name = inputValue.split(' ').slice(1).join(' ').trim();
        if (name) {
            set({ conversationState: 'awaiting_email', pendingMemberName: name });
            const agentMessage: Message = { text: `Sure, what is ${name}'s email address?`, sender: 'agent' };
            set({ messages: [...get().messages, agentMessage] });
            return;
        }
    }
    
    // Fallback message for now
    const agentMessage: Message = { text: "I've received your message. The full chat logic is still being built.", sender: 'agent' };
    set({ messages: [...get().messages, agentMessage] });
  },
  
  handleLogout: async (router) => {
    try {
      await logout();
      router.push('/');
    } catch (error) {
      console.error("Logout failed", error);
      router.push('/'); // Force redirect even if logout fails
    }
  },
}));