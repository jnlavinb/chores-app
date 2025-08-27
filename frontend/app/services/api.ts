// frontend/app/services/api.ts

import { Family, User } from '../models/family';
import { Chore } from '@/app/models/chore';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export const getFamily = async (familyId: number, token: string): Promise<Family> => {
  const response = await fetch(`${API_URL}/families/${familyId}`, {
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    throw new Error('Failed to fetch family data');
  }

  return response.json();
};

export const updateFamilyDescription = async (
  familyId: number, 
  description: string, 
  token: string
): Promise<Family> => {
  const response = await fetch(`${API_URL}/families/${familyId}`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify({ description }),
  });

  if (!response.ok) {
    throw new Error('Failed to update family description');
  }

  return response.json();
};

export const addFamilyMembers = async (
  familyId: number,
  members: { name: string }[],
  token: string
): Promise<User[]> => {
  const response = await fetch(`${API_URL}/families/${familyId}/members`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(members),
  });

  if (!response.ok) {
    throw new Error('Failed to add family members');
  }

  return response.json();
};

export const getTodayBriefing = async (token: string): Promise<Chore[]> => {
  const response = await fetch(`${API_URL}/users/me/today-briefing`, {
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    throw new Error('Failed to fetch today\'s briefing');
  }

  return response.json();
};

export const updateChoreStatus = async (
  choreId: number,
  status: string,
  token: string
): Promise<Chore> => {
  const response = await fetch(`${API_URL}/chores/${choreId}`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify({ status }),
  });

  if (!response.ok) {
    throw new Error('Failed to update chore status');
  }

  return response.json();
};

export const getChores = async (token: string): Promise<Chore[]> => {
  const response = await fetch(`${API_URL}/chores/`, {
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    throw new Error('Failed to fetch chores');
  }

  return response.json();
};

export const createChore = async (
  choreData: { description: string },
  token: string
): Promise<Chore> => {
  const response = await fetch(`${API_URL}/chores/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(choreData),
  });

  if (!response.ok) {
    throw new Error('Failed to create chore');
  }

  return response.json();
};