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
    credentials: 'include', // This is the crucial part!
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
  // THE FIX: Allow an optional email property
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

export const updateChoreStatus = async (
  choreId: number,
  status: string,
): Promise<Chore> => {
  const response = await fetch(`${API_URL}/chores/${choreId}`, getFetchOptions('PATCH', { status }));

  if (!response.ok) {
    throw new Error('Failed to update chore status');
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

export const createChore = async (
  choreData: { description: string },
): Promise<Chore> => {
  const response = await fetch(`${API_URL}/chores/`, getFetchOptions('POST', choreData));

  if (!response.ok) {
    throw new Error('Failed to create chore');
  }

  return response.json();
};

// New function for logging out
export const logout = async (): Promise<void> => {
    // We will create this endpoint in the backend next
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