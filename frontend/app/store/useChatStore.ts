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
    const { currentUser, family, messages, onboardingStep, conversationState, pendingMemberName, choreToPostpone, fetchAndUpdateChores } = get();
    if (inputValue.trim() === '' || !currentUser || !family) return;

    const userMessage: Message = { text: inputValue, sender: 'user' };
    set({ messages: [...messages, userMessage] });
    
    const lowercasedInput = inputValue.toLowerCase();
    
    // --- Lógica de conversación por estado (traducida) ---
    if (conversationState === 'awaiting_email' && pendingMemberName) {
        try {
            await addFamilyMembers(family.id, [{ name: pendingMemberName, email: inputValue }]);
            const agentMessage: Message = { text: `¡Hecho! Le he enviado una invitación a ${pendingMemberName}.`, sender: 'agent' };
            set({ messages: [...get().messages, agentMessage], conversationState: 'idle', pendingMemberName: null });
        } catch (error) {
            const errorMessage: Message = { text: "Lo siento, no pude enviar la invitación. Por favor, revisa el email e inténtalo de nuevo.", sender: 'agent' };
            set({ messages: [...get().messages, errorMessage], conversationState: 'idle', pendingMemberName: null });
        }
        return;
    }
    
    if (conversationState === 'awaiting_postpone_confirm' && choreToPostpone) {
        if (['sí', 'si', 'dale', 'ok'].some(w => lowercasedInput.includes(w))) {
            const tomorrow = new Date();
            tomorrow.setDate(tomorrow.getDate() + 1);
            const newDueDate = tomorrow.toISOString().split('T')[0];

            try {
                await updateChore(choreToPostpone.id, { due_date: newDueDate });
                await fetchAndUpdateChores();
                const agentMessage: Message = { text: "Ok, la he movido para mañana.", sender: 'agent' };
                set(state => ({
                    messages: [...state.messages, agentMessage],
                    conversationState: 'idle',
                    choreToPostpone: null
                }));
            } catch (error) {
                const errorMessage: Message = { text: "Lo siento, no pude actualizar la tarea. Por favor, inténtalo de nuevo.", sender: 'agent' };
                set({ messages: [...get().messages, errorMessage], conversationState: 'idle', choreToPostpone: null });
            }
        } else {
            const agentMessage: Message = { text: "Entendido, la dejaré como estaba por ahora.", sender: 'agent' };
            set({ messages: [...get().messages, agentMessage], conversationState: 'idle', choreToPostpone: null });
        }
        return;
    }

    // --- Lógica de Onboarding (traducida) ---
    if (onboardingStep === 'description') {
      try {
        const updatedFamily = await updateFamilyDescription(family.id, inputValue);
        set({ family: updatedFamily, onboardingStep: 'members' });
        const agentMessage: Message = { text: "¡Genial, gracias! Ahora, ¿quiénes son los miembros de tu familia? (Puedes listarlos separados por comas)", sender: 'agent' };
        set({ messages: [...get().messages, agentMessage] });
      } catch (error) {
        const errorMessage: Message = { text: "Lo siento, tuve problemas para guardar eso. Por favor, inténtalo de nuevo.", sender: 'agent' };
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
         const agentMessage: Message = { text: "¡Perfecto! Los he añadido a todos. ¿Cómo te puedo ayudar hoy?", sender: 'agent' };
         set({ messages: [...get().messages, agentMessage] });
       } catch (error) {
         const errorMessage: Message = { text: "Lo siento, tuve problemas para añadirlos. Por favor, inténtalo de nuevo.", sender: 'agent' };
         set({ messages: [...get().messages, errorMessage] });
       }
       return;
    }
    
    // Lógica de Chat Regular (traducida y ajustada)
    const postponeKeywords = ["no puedo", "posponer", "aplazar"];
    if (postponeKeywords.some(keyword => lowercasedInput.includes(keyword))) {
        const chore = get().pendingChores.find(c => lowercasedInput.includes(c.description.toLowerCase()));
        
        if (chore) {
            set({ conversationState: 'awaiting_postpone_confirm', choreToPostpone: chore });
            const agentMessage: Message = { text: `¡No hay problema! ¿Muevo "${chore.description}" para mañana?`, sender: 'agent' };
            set({ messages: [...get().messages, agentMessage] });
        } else {
            const agentMessage: Message = { text: "No estoy seguro de a qué tarea te refieres. ¿Puedes ser más específico?", sender: 'agent' };
            set({ messages: [...get().messages, agentMessage] });
        }
        return;
    }
    
    const inviteKeywords = ['invita a', 'añade a'];
    if (inviteKeywords.some(keyword => lowercasedInput.startsWith(keyword))) {
        const name = inputValue.replace(new RegExp(inviteKeywords.join('|'), 'i'), '').trim();
        if (name) {
            set({ conversationState: 'awaiting_email', pendingMemberName: name });
            const agentMessage: Message = { text: `Claro, ¿cuál es el email de ${name}?`, sender: 'agent' };
            set({ messages: [...get().messages, agentMessage] });
            return;
        }
    }
    
    // Mensaje por defecto
    const agentMessage: Message = { text: "No estoy seguro de cómo ayudarte con eso todavía.", sender: 'agent' };
    set({ messages: [...get().messages, agentMessage] });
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

