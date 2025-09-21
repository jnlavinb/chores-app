// frontend/app/store/useAuthStore.ts (Versión Definitiva)
import { create } from 'zustand';
import { User } from '../models/family';
import { getCurrentUser, logout } from '../services/api';
import { AppRouterInstance } from 'next/dist/shared/lib/app-router-context.shared-runtime';

interface AuthState {
  currentUser: User | null;
  isLoading: boolean;
  error: string | null;
  initializeSession: (router: AppRouterInstance) => Promise<void>;
  handleLogout: (router: AppRouterInstance) => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  currentUser: null,
  isLoading: true, // El estado inicial es 'cargando'
  error: null,

  initializeSession: async (router) => {
    // No establecemos isLoading a true aquí porque ya es el estado inicial.
    try {
      const user = await getCurrentUser();
      if (user) {
        set({ currentUser: user, isLoading: false });
      } else {
        // Si no hay usuario, la sesión no es válida.
        set({ currentUser: null, isLoading: false });
        router.push('/login');
      }
    } catch (error) {
      // Este catch es por si getCurrentUser tuviera un error inesperado
      console.error("Session initialization failed unexpectedly:", error);
      set({ currentUser: null, isLoading: false });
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
      router.push('/login');
    }
  },
}));