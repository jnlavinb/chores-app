// frontend/app/models/family.ts

// This interface matches the User schema in the backend
export interface User {
  id: number;
  name: string;
  email: string;
  family_id: number;
  onboarding_step: string; // e.g., 'description_pending', 'completed'
  created_at: string; // Using string for date/time for simplicity
}

// This interface matches the Family schema in the backend
export interface Family {
  id: number;
  name: string;
  description?: string; // Optional property
  created_at: string;
  users: User[];
}