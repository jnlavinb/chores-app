// frontend/app/components/dashboard/TaskCard.tsx
"use client";

import { Task } from '@/types/task';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Checkbox } from '@/components/ui/checkbox';

interface TaskCardProps {
  task: Task;
}

export default function TaskCard({ task }: TaskCardProps) {
  const isCompleted = task.status === 'completed';

  return (
    <Card className={`transition-all ${isCompleted ? 'opacity-60' : 'opacity-100'}`}>
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-start gap-3 flex-1">
            <Checkbox 
              checked={isCompleted} 
              disabled 
              className="mt-1"
              aria-label={`Task ${isCompleted ? 'completed' : 'pending'}`}
            />
            <div className="flex-1">
              <CardTitle className={`text-base ${isCompleted ? 'line-through text-muted-foreground' : ''}`}>
                {task.description}
              </CardTitle>
              {task.due_date && (
                <CardDescription className="mt-1">
                  Due: {new Date(task.due_date).toLocaleDateString()}
                </CardDescription>
              )}
            </div>
          </div>
          <div className={`px-2 py-1 rounded-full text-xs font-medium ${
            isCompleted 
              ? 'bg-green-100 text-green-800' 
              : 'bg-yellow-100 text-yellow-800'
          }`}>
            {isCompleted ? 'Done' : 'Pending'}
          </div>
        </div>
      </CardHeader>
      {task.assignee_id && (
        <CardContent className="pt-0">
          <p className="text-sm text-muted-foreground">
            Assigned to: User #{task.assignee_id}
          </p>
        </CardContent>
      )}
    </Card>
  );
}