import { create } from 'zustand';
import { User } from '../models/family';
import { getCurrentUser, logout } from '../services/api';
import { AppRouterInstance } from 'next/dist/shared/lib/app-router-context.shared-runtime';
import { useMessageStore } from './useMessageStore';

interface AuthState {
  currentUser: User | null;
  isLoading: boolean;
  error: string | null;
  initializeSession: (router: AppRouterInstance) => Promise<void>;
  handleLogout: (router: AppRouterInstance) => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  currentUser: null,
  isLoading: true,
  error: null,

  initializeSession: async (router) => {
    try {
      set({ isLoading: true, error: null });
      const user = await getCurrentUser();
      set({ currentUser: user, isLoading: false });
    } catch (error) {
      console.error("Session initialization failed:", error);
      set({ currentUser: null, isLoading: false, error: 'Failed to initialize session.' });
      router.push('/login');
    }
  },

  handleLogout: async (router) => {
    try {
      await logout();
    } catch (error) {
      console.error("Logout API call failed:", error);
    } finally {
      set({ currentUser: null, error: null });
      
      // Ahora esta llamada es válida porque 'resetMessages' existe en la interfaz.
      useMessageStore.getState().resetMessages();

      router.push('/login');
    }
  },
}));