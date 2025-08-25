// frontend/app/models/chore.ts
export interface Chore {
  id: number;
  description: string;
  status: string;
  due_date?: string;
  family_id: number;
  assignee_id?: number;
  created_at: string;
  updated_at?: string;
}