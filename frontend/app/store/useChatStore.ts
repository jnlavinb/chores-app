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
  getCurrentUser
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
    const { currentUser, family, messages, onboardingStep, conversationState, pendingMemberName, choreToPostpone, fetchAndUpdateChores } = get();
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
    
    if (conversationState === 'awaiting_postpone_confirm' && choreToPostpone) {
        if (['yes', 'yep', 'yeah', 'do it'].some(w => lowercasedInput.includes(w))) {
            const tomorrow = new Date();
            tomorrow.setDate(tomorrow.getDate() + 1);
            const newDueDate = tomorrow.toISOString().split('T')[0];

            try {
                await updateChore(choreToPostpone.id, { due_date: newDueDate });
                await fetchAndUpdateChores();
                const agentMessage: Message = { text: "Okay, I've moved it to tomorrow for you.", sender: 'agent' };
                set(state => ({
                    messages: [...state.messages, agentMessage],
                    conversationState: 'idle',
                    choreToPostpone: null
                }));
            } catch (error) {
                const errorMessage: Message = { text: "Sorry, I couldn't update the chore. Please try again.", sender: 'agent' };
                set({ messages: [...get().messages, errorMessage], conversationState: 'idle', choreToPostpone: null });
            }
        } else {
            const agentMessage: Message = { text: "Okay, I'll leave it as is for now.", sender: 'agent' };
            set({ messages: [...get().messages, agentMessage], conversationState: 'idle', choreToPostpone: null });
        }
        return;
    }

    // --- Onboarding Logic ---
    if (onboardingStep === 'description') {
      try {
        const updatedFamily = await updateFamilyDescription(family.id, inputValue);
        set({ family: updatedFamily, onboardingStep: 'members' });
        const agentMessage: Message = { text: "Great, thank you! Now, who are the members of your family? (You can list them separated by commas)", sender: 'agent' };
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
    
    // THE FIX: Made keywords less restrictive.
    const postponeKeywords = ["can't", "cannot", "won't", "postpone"];
    if (postponeKeywords.some(keyword => lowercasedInput.includes(keyword))) {
        const stopWords = ['a', 'an', 'the', 'it', 'is', 'my'];
        const significantChoreWords = (choreDesc: string) => 
            choreDesc.toLowerCase().split(' ').filter(word => !stopWords.includes(word) && word.length > 2);

        const chore = get().pendingChores.find(c => {
            const keywords = significantChoreWords(c.description);
            return keywords.length > 0 && keywords.every(kw => lowercasedInput.includes(kw));
        });
        
        if (chore) {
            set({ conversationState: 'awaiting_postpone_confirm', choreToPostpone: chore });
            const agentMessage: Message = { text: `No problem. Should I move "${chore.description}" to tomorrow?`, sender: 'agent' };
            set({ messages: [...get().messages, agentMessage] });
        } else {
            const agentMessage: Message = { text: "I'm not sure which chore you mean. Can you be more specific?", sender: 'agent' };
            set({ messages: [...get().messages, agentMessage] });
        }
        return;
    }
    
    const addChoreKeywords = ['add chore', 'new task', 'add to list'];
    if (addChoreKeywords.some(keyword => lowercasedInput.startsWith(keyword))) {
        const description = inputValue.replace(new RegExp(addChoreKeywords.join('|'), 'i'), '').trim();
        if (description) {
            try {
                await createChore({ description });
                await fetchAndUpdateChores();
                set(state => ({ 
                    messages: [...state.messages, { text: `Okay, I've added "${description}" to the list.`, sender: 'agent' }]
                }));
            } catch (error) {
                const errorMessage: Message = { text: "Sorry, I couldn't add that chore.", sender: 'agent' };
                set({ messages: [...get().messages, errorMessage] });
            }
            return;
        }
    }
    
    const inviteKeywords = ['invite', 'add member'];
    if (inviteKeywords.some(keyword => lowercasedInput.startsWith(keyword))) {
        const name = inputValue.replace(new RegExp(inviteKeywords.join('|'), 'i'), '').trim();
        if (name) {
            set({ conversationState: 'awaiting_email', pendingMemberName: name });
            const agentMessage: Message = { text: `Sure, what is ${name}'s email address?`, sender: 'agent' };
            set({ messages: [...get().messages, agentMessage] });
            return;
        }
    }
    
    const agentMessage: Message = { text: "I'm not sure how to help with that yet.", sender: 'agent' };
    set({ messages: [...get().messages, agentMessage] });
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

