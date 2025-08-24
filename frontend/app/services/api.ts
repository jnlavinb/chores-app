// frontend/app/services/api.ts

import { Family } from '../models/family';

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