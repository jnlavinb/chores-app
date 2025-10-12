// frontend/app/services/api.ts

import { useErrorStore } from '../store/useErrorStore';
import { User } from '../models/family';
import { Chore } from '@/app/models/chore';
import { Task } from '@/types/task';

// --- [CREACIÓN] Tipos de datos para la API de Chat ---
export interface ReplyOption {
  type: 'buttons' | 'multiselect';
  label: string;
  payload: {
    options: { label: string; value: string }[];
  };
}

export interface ChatResponse {
  response: string;
  reply_options?: ReplyOption;
}

const API_URL = process.env.NEXT_PUBLIC_API_URL || '/api';

const getFetchOptions = (method: string, body?: any) => {
  const options: RequestInit = { method, headers: { 'Content-Type': 'application/json' }, credentials: 'include' };
  if (body) { options.body = JSON.stringify(body); }
  return options;
};

async function handleApiError(response: Response, defaultErrorMessage: string): Promise<null> {
  let errorDetail = defaultErrorMessage;
  try {
    const errorData = await response.json();
    errorDetail = errorData.detail || defaultErrorMessage;
  } catch (e) {
    errorDetail = response.statusText || defaultErrorMessage;
  }
  useErrorStore.getState().setError(errorDetail);
  return null;
}

export const login = async (formData: URLSearchParams): Promise<boolean> => {
    try {
        const response = await fetch(`${API_URL}/token`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            credentials: 'include',
            body: formData,
        });
        if (!response.ok) {
            await handleApiError(response, 'Failed to login');
            return false;
        }
        return true;
    } catch (error) {
        useErrorStore.getState().setError("I'm having trouble connecting. Please try again.");
        return false;
    }
};

export const sendMessage = async (message: string): Promise<ChatResponse | null> => {
  try {
    const response = await fetch(`${API_URL}/chat`, getFetchOptions('POST', { message }));
    if (!response.ok) return handleApiError(response, 'Failed to send message');
    return response.json();
  } catch (error) {
    useErrorStore.getState().setError("I'm having trouble connecting. Please try again.");
    return null;
  }
};

export const getCurrentUser = async (): Promise<User | null> => {
  try {
    const response = await fetch(`${API_URL}/users/me/`, getFetchOptions('GET'));
    if (!response.ok) throw new Error('Not authenticated');
    return response.json();
  } catch (error) {
    console.error("Auth check failed, user will be redirected.");
    return null;
  }
};

export const getTodayBriefing = async (): Promise<Chore[] | null> => {
    try {
        const response = await fetch(`${API_URL}/users/me/today-briefing`, getFetchOptions('GET'));
        if (!response.ok) return handleApiError(response, "Failed to fetch today's briefing");
        return response.json();
    } catch (error) {
        useErrorStore.getState().setError("Could not get briefing. Please check your connection.");
        return null;
    }
};

export const updateChore = async (choreId: number, choreData: { status?: string; due_date?: string }): Promise<Chore | null> => {
    try {
        const response = await fetch(`${API_URL}/chores/${choreId}`, getFetchOptions('PATCH', choreData));
        if (!response.ok) return handleApiError(response, 'Failed to update chore');
        return response.json();
    } catch (error) {
        useErrorStore.getState().setError("Could not update chore. Please check your connection.");
        return null;
    }
};

export const getChores = async (): Promise<Chore[] | null> => {
    try {
        const response = await fetch(`${API_URL}/chores/`, getFetchOptions('GET'));
        if (!response.ok) return handleApiError(response, 'Failed to fetch chores');
        return response.json();
    } catch (error) {
        useErrorStore.getState().setError("Could not fetch chores. Please check your connection.");
        return null;
    }
};

export const createChore = async (choreData: { description: string }): Promise<Chore | null> => {
    try {
        const response = await fetch(`${API_URL}/chores/`, getFetchOptions('POST', choreData));
        if (!response.ok) return handleApiError(response, 'Failed to create chore');
        return response.json();
    } catch (error) {
        useErrorStore.getState().setError("Could not create chore. Please check your connection.");
        return null;
    }
};

export const logout = async (): Promise<boolean> => {
    try {
        const response = await fetch(`${API_URL}/logout`, getFetchOptions('POST'));
        if (!response.ok) {
            await handleApiError(response, 'Logout failed');
            return false;
        }
        return true;
    } catch (error) {
        useErrorStore.getState().setError("Could not log out. Please check your connection.");
        return false;
    }
};

export const getTodayTasks = async (): Promise<Task[] | null> => {
    try {
        const response = await fetch(`${API_URL}/users/me/today-briefing`, getFetchOptions('GET'));
        if (!response.ok) return handleApiError(response, "Failed to fetch today's tasks");
        return response.json();
    } catch (error) {
        useErrorStore.getState().setError("Could not get today's tasks. Please check your connection.");
        return null;
    }
};

