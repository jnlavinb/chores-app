// frontend/app/services/api.ts

import { Family, User } from '../models/family';
import { Chore } from '@/app/models/chore';

const API_URL = process.env.NEXT_PUBLIC_API_URL || '/api';

// Helper function to configure fetch options
const getFetchOptions = (method: string, body?: any) => {
  const options: RequestInit = {
    method: method,
    headers: {
      'Content-Type': 'application/json',
    },
    credentials: 'include',
  };
  if (body) {
    options.body = JSON.stringify(body);
  }
  return options;
};


export const getFamily = async (familyId: number): Promise<Family> => {
  const response = await fetch(`${API_URL}/families/${familyId}`, {
    method: 'GET',
    credentials: 'include',
  });

  if (!response.ok) {
    throw new Error('Failed to fetch family data');
  }

  return response.json();
};

export const updateFamilyDescription = async (
  familyId: number, 
  description: string, 
): Promise<Family> => {
  const response = await fetch(`${API_URL}/families/${familyId}`, getFetchOptions('PUT', { description }));

  if (!response.ok) {
    throw new Error('Failed to update family description');
  }

  return response.json();
};

export const addFamilyMembers = async (
  familyId: number,
  members: { name: string; email?: string }[],
): Promise<User[]> => {
  const response = await fetch(`${API_URL}/families/${familyId}/members`, getFetchOptions('POST', members));

  if (!response.ok) {
    throw new Error('Failed to add family members');
  }

  return response.json();
};

export const getTodayBriefing = async (): Promise<Chore[]> => {
  const response = await fetch(`${API_URL}/users/me/today-briefing`, {
    method: 'GET',
    credentials: 'include',
  });

  if (!response.ok) {
    throw new Error('Failed to fetch today\'s briefing');
  }

  return response.json();
};

export const updateChore = async (
  choreId: number,
  choreData: { status?: string; due_date?: string },
): Promise<Chore> => {
  const response = await fetch(`${API_URL}/chores/${choreId}`, getFetchOptions('PATCH', choreData));

  if (!response.ok) {
    throw new Error('Failed to update chore');
  }

  return response.json();
};

export const getChores = async (): Promise<Chore[]> => {
  const response = await fetch(`${API_URL}/chores/`, {
    method: 'GET',
    credentials: 'include',
  });

  if (!response.ok) {
    throw new Error('Failed to fetch chores');
  }

  return response.json();
};

export interface ChatApiResponse {
  text: string;
  next_state?: string; 
  context?: Record<string, any>;
}

export const postChatMessage = async (
  text: string,
  conversation_state?: string, 
  context?: Record<string, any>
): Promise<ChatApiResponse> => {
  const body = { text, conversation_state, context }; 
  const response = await fetch(`${API_URL}/chat`, getFetchOptions('POST', body));

  if (!response.ok) {
    throw new Error('Failed to send message to chat');
  }
  return response.json();
};

export const createChore = async (
  choreData: { description: string },
): Promise<Chore> => {
  const response = await fetch(`${API_URL}/chores/`, getFetchOptions('POST', choreData));

  if (!response.ok) {
    throw new Error('Failed to create chore');
  }

  return response.json();
};

export const logout = async (): Promise<void> => {
    const response = await fetch(`${API_URL}/logout`, {
        method: 'POST',
        credentials: 'include',
    });

    if (!response.ok) {
        throw new Error('Logout failed');
    }
};

export const getCurrentUser = async (): Promise<User> => {
  const response = await fetch(`${API_URL}/users/me/`, {
    method: 'GET',
    credentials: 'include',
  });

  if (!response.ok) {
    throw new Error('Failed to fetch current user');
  }

  return response.json();
};

export const getChatInit = async (): Promise<{ initial_message: string }> => {
  const response = await fetch(`${API_URL}/chat/init`, {
    method: 'GET',
    credentials: 'include',
  });

  if (!response.ok) {
    throw new Error('Failed to initialize chat');
  }

  return response.json();
};

export const sendMessageToChat = async (message: string): Promise<string> => {
  const response = await fetch(`${API_URL}/chat`, getFetchOptions('POST', { message }));

  if (!response.ok) {
    throw new Error('Failed to send message');
  }

  const data = await response.json();
  return data.reply;
};