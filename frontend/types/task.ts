// frontend/types/task.ts

export interface Task {
  id: number;
  description: string;
  status: string;
  due_date?: string;
  family_id: number;
  assignee_id?: number;
  created_at: string;
  updated_at?: string;
  is_recurrent: boolean;
  recurrence_days?: number[];
}