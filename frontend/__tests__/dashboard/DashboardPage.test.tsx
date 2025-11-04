import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import DashboardPage from '@/app/dashboard/page';
import { getCurrentUser, getTodayTasks } from '@/app/services/api';
import { useRouter } from 'next/navigation';
import { Task } from '@/types/task';
import { User } from '@/app/models/family';

// Mock next/navigation
const mockPush = jest.fn();
jest.mock('next/navigation', () => ({
  useRouter: jest.fn(),
}));

// Mock API service
jest.mock('@/app/services/api', () => ({
  getCurrentUser: jest.fn(),
  getTodayTasks: jest.fn(),
}));

// Mock TodayTasksList component
jest.mock('@/app/components/dashboard/TodayTasksList', () => {
  return function MockTodayTasksList({ tasks }: { tasks: Task[] }) {
    if (tasks.length === 0) {
      return <div>No tasks for today</div>;
    }
    
    return (
      <div data-testid="tasks-list">
        {tasks.map((task) => (
          <div key={task.id} data-testid={`task-${task.id}`}>
            {task.description} - {task.status}
          </div>
        ))}
      </div>
    );
  };
});

const mockUser: User = {
  id: 1,
  name: 'Test User',
  email: 'test@example.com',
  family_id: 1,
  status: 'active',
  onboarding_step: 'completed',
  created_at: '2025-11-04T10:00:00Z',
  weekly_planning_completed: false,
  last_planning_offer_date: null,
};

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

describe('DashboardPage Integration Tests', () => {
  beforeEach(() => {
    mockPush.mockClear();
    (useRouter as jest.Mock).mockReturnValue({
      push: mockPush,
    });
    (getCurrentUser as jest.Mock).mockClear();
    (getTodayTasks as jest.Mock).mockClear();
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  describe('AC5: Test de protección de ruta (redirección a /login)', () => {
    it('should redirect to /login when user is not authenticated', async () => {
      (getCurrentUser as jest.Mock).mockResolvedValue(null);

      render(<DashboardPage />);

      await waitFor(() => {
        expect(mockPush).toHaveBeenCalledWith('/login');
      });
    });

    it('should render dashboard when user is authenticated', async () => {
      (getCurrentUser as jest.Mock).mockResolvedValue(mockUser);
      (getTodayTasks as jest.Mock).mockResolvedValue(mockTasks);

      render(<DashboardPage />);

      await waitFor(() => {
        expect(screen.getByTestId('tasks-list')).toBeInTheDocument();
      });

      expect(mockPush).not.toHaveBeenCalledWith('/login');
    });
  });

  describe('AC1: Test de renderizado básico (loading + lista vacía)', () => {
    it('should show empty list when no tasks are returned', async () => {
      (getCurrentUser as jest.Mock).mockResolvedValue(mockUser);
      (getTodayTasks as jest.Mock).mockResolvedValue([]);

      render(<DashboardPage />);

      await waitFor(() => {
        expect(screen.getByText(/no tasks for today/i)).toBeInTheDocument();
      });
    });
  });

  describe('AC2: Test con 3 tareas mockeadas', () => {
    it('should render 3 tasks correctly', async () => {
      (getCurrentUser as jest.Mock).mockResolvedValue(mockUser);
      (getTodayTasks as jest.Mock).mockResolvedValue(mockTasks);

      render(<DashboardPage />);

      await waitFor(() => {
        expect(screen.getByTestId('tasks-list')).toBeInTheDocument();
      });

      expect(screen.getByTestId('task-1')).toBeInTheDocument();
      expect(screen.getByTestId('task-2')).toBeInTheDocument();
      expect(screen.getByTestId('task-3')).toBeInTheDocument();

      expect(screen.getByText(/Tarea pendiente 1/i)).toBeInTheDocument();
      expect(screen.getByText(/Tarea completada/i)).toBeInTheDocument();
      expect(screen.getByText(/Tarea pendiente 2/i)).toBeInTheDocument();
    });
  });

  describe('AC3: Test de distinción de estados (completada vs pendiente)', () => {
    it('should distinguish between completed and pending tasks', async () => {
      (getCurrentUser as jest.Mock).mockResolvedValue(mockUser);
      (getTodayTasks as jest.Mock).mockResolvedValue(mockTasks);

      render(<DashboardPage />);

      await waitFor(() => {
        expect(screen.getByTestId('tasks-list')).toBeInTheDocument();
      });

      const task1 = screen.getByTestId('task-1');
      const task2 = screen.getByTestId('task-2');
      const task3 = screen.getByTestId('task-3');

      expect(task1).toHaveTextContent('pending');
      expect(task2).toHaveTextContent('completed');
      expect(task3).toHaveTextContent('pending');
    });
  });

  describe('AC4: Test de manejo de errores de red', () => {
    it('should handle network errors gracefully', async () => {
      // Suppress console.error for this test as it's expected behavior
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
      
      (getCurrentUser as jest.Mock).mockResolvedValue(mockUser);
      (getTodayTasks as jest.Mock).mockRejectedValue(new Error('Network error'));

      render(<DashboardPage />);

      await waitFor(() => {
        expect(screen.getByText(/an unexpected error occurred/i)).toBeInTheDocument();
      });
      
      // Restore console.error
      consoleSpy.mockRestore();
    });

    it('should handle 401 unauthorized error and redirect', async () => {
      (getCurrentUser as jest.Mock).mockResolvedValue(null);

      render(<DashboardPage />);

      await waitFor(() => {
        expect(mockPush).toHaveBeenCalledWith('/login');
      });
    });

    it('should handle API error when getTodayTasks returns null', async () => {
      (getCurrentUser as jest.Mock).mockResolvedValue(mockUser);
      (getTodayTasks as jest.Mock).mockResolvedValue(null);

      render(<DashboardPage />);

      await waitFor(() => {
        expect(screen.getByText(/failed to load tasks/i)).toBeInTheDocument();
      });
    });
  });

  describe('Integration: Full user flow', () => {
    it('should complete full flow: authenticated user -> loading -> tasks displayed', async () => {
      (getCurrentUser as jest.Mock).mockResolvedValue(mockUser);
      (getTodayTasks as jest.Mock).mockResolvedValue(mockTasks);

      render(<DashboardPage />);

      // Wait for tasks to load
      await waitFor(() => {
        expect(screen.getByTestId('tasks-list')).toBeInTheDocument();
      }, { timeout: 3000 });

      // Verify all tasks are displayed
      expect(screen.getByTestId('task-1')).toBeInTheDocument();
      expect(screen.getByTestId('task-2')).toBeInTheDocument();
      expect(screen.getByTestId('task-3')).toBeInTheDocument();

      // Verify API was called correctly
      expect(getCurrentUser).toHaveBeenCalledTimes(1);
      expect(getTodayTasks).toHaveBeenCalledTimes(1);
    });
  });
});
