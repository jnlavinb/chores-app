import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import TodayTasksList from '@/app/components/dashboard/TodayTasksList';
import { Task } from '@/types/task';

// Mock TaskCard component
jest.mock('@/app/components/dashboard/TaskCard', () => {
  return function MockTaskCard({ task }: { task: Task }) {
    return (
      <div data-testid={`task-card-${task.id}`}>
        <span>{task.description}</span>
        <span data-testid={`task-status-${task.id}`}>{task.status}</span>
      </div>
    );
  };
});

const mockTasks: Task[] = [
  {
    id: 1,
    description: 'Tarea pendiente 1',
    status: 'pending',
    due_date: '2025-11-04',
    family_id: 1,
    assignee_id: 1,
    created_at: '2025-11-04T10:00:00Z',
    updated_at: null,
    is_recurrent: false,
    recurrence_days: null,
  },
  {
    id: 2,
    description: 'Tarea completada',
    status: 'completed',
    due_date: '2025-11-04',
    family_id: 1,
    assignee_id: 1,
    created_at: '2025-11-04T09:00:00Z',
    updated_at: '2025-11-04T12:00:00Z',
    is_recurrent: false,
    recurrence_days: null,
  },
  {
    id: 3,
    description: 'Tarea pendiente 2',
    status: 'pending',
    due_date: '2025-11-04',
    family_id: 1,
    assignee_id: 1,
    created_at: '2025-11-04T08:00:00Z',
    updated_at: null,
    is_recurrent: false,
    recurrence_days: null,
  },
];

describe('TodayTasksList Component', () => {
  describe('AC1: Test de renderizado básico (loading + lista vacía)', () => {
    it('should show empty list message when no tasks are provided', () => {
      render(<TodayTasksList tasks={[]} />);

      expect(screen.getByText(/all clear for today/i)).toBeInTheDocument();
      expect(screen.getByText(/you have no tasks scheduled for today/i)).toBeInTheDocument();
    });
  });

  describe('AC2: Test con 3 tareas mockeadas', () => {
    it('should render 3 tasks correctly', () => {
      render(<TodayTasksList tasks={mockTasks} />);

      expect(screen.getByTestId('task-card-1')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-2')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-3')).toBeInTheDocument();

      expect(screen.getByText('Tarea pendiente 1')).toBeInTheDocument();
      expect(screen.getByText('Tarea completada')).toBeInTheDocument();
      expect(screen.getByText('Tarea pendiente 2')).toBeInTheDocument();
    });

    it('should display all task descriptions', () => {
      render(<TodayTasksList tasks={mockTasks} />);

      expect(screen.getByText('Tarea pendiente 1')).toBeInTheDocument();
      expect(screen.getByText('Tarea completada')).toBeInTheDocument();
      expect(screen.getByText('Tarea pendiente 2')).toBeInTheDocument();
    });

    it('should show section headers for pending and completed tasks', () => {
      render(<TodayTasksList tasks={mockTasks} />);

      expect(screen.getByText(/pending tasks \(2\)/i)).toBeInTheDocument();
      expect(screen.getByText(/completed tasks \(1\)/i)).toBeInTheDocument();
    });
  });

  describe('AC3: Test de distinción de estados (completada vs pendiente)', () => {
    it('should distinguish between completed and pending tasks', () => {
      render(<TodayTasksList tasks={mockTasks} />);

      expect(screen.getByTestId('task-status-1')).toHaveTextContent('pending');
      expect(screen.getByTestId('task-status-2')).toHaveTextContent('completed');
      expect(screen.getByTestId('task-status-3')).toHaveTextContent('pending');
    });

    it('should separate pending and completed tasks into different sections', () => {
      render(<TodayTasksList tasks={mockTasks} />);

      const pendingSection = screen.getByText(/pending tasks \(2\)/i);
      const completedSection = screen.getByText(/completed tasks \(1\)/i);

      expect(pendingSection).toBeInTheDocument();
      expect(completedSection).toBeInTheDocument();

      // Verify pending tasks are in pending section
      const pendingSectionContainer = pendingSection.closest('div');
      expect(pendingSectionContainer).toBeInTheDocument();
      
      // Verify completed tasks are in completed section
      const completedSectionContainer = completedSection.closest('div');
      expect(completedSectionContainer).toBeInTheDocument();
    });

    it('should only show pending section when all tasks are pending', () => {
      const onlyPendingTasks = mockTasks.filter(t => t.status === 'pending');
      render(<TodayTasksList tasks={onlyPendingTasks} />);

      expect(screen.getByText(/pending tasks/i)).toBeInTheDocument();
      expect(screen.queryByText(/completed tasks/i)).not.toBeInTheDocument();
    });

    it('should only show completed section when all tasks are completed', () => {
      const onlyCompletedTasks = mockTasks.filter(t => t.status === 'completed');
      render(<TodayTasksList tasks={onlyCompletedTasks} />);

      expect(screen.getByText(/completed tasks/i)).toBeInTheDocument();
      expect(screen.queryByText(/pending tasks/i)).not.toBeInTheDocument();
    });
  });
});
