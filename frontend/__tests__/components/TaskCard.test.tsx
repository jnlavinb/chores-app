import React from 'react';
import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import TaskCard from '@/app/components/dashboard/TaskCard';
import { Task } from '@/types/task';

// Mock data based on Task interface
const mockTask: Task = {
  id: 1,
  description: 'Test task description',
  status: 'pending',
  due_date: '2025-11-04',
  family_id: 1,
  assignee_id: 1,
  created_at: '2025-11-04T10:00:00Z',
  updated_at: undefined,
  is_recurrent: false,
  recurrence_days: undefined,
};

const mockCompletedTask: Task = {
  ...mockTask,
  id: 2,
  description: 'Completed task',
  status: 'completed',
};

describe('TaskCard Component', () => {
  describe('AC3: Test de distinción de estados (completada vs pendiente)', () => {
    it('should render pending task correctly', () => {
      render(<TaskCard task={mockTask} />);
      
      expect(screen.getByText('Test task description')).toBeInTheDocument();
      const checkbox = screen.getByRole('checkbox', { name: /task pending/i });
      expect(checkbox).toBeInTheDocument();
      expect(checkbox).not.toBeChecked();
      expect(screen.getByText('Pending')).toBeInTheDocument();
    });

    it('should render completed task correctly', () => {
      render(<TaskCard task={mockCompletedTask} />);
      
      expect(screen.getByText('Completed task')).toBeInTheDocument();
      const checkbox = screen.getByRole('checkbox', { name: /task completed/i });
      expect(checkbox).toBeInTheDocument();
      expect(checkbox).toBeChecked();
      expect(screen.getByText('Done')).toBeInTheDocument();
    });

    it('should apply different styles for completed vs pending tasks', () => {
      const { container, rerender } = render(<TaskCard task={mockTask} />);
      
      // Find the Card element using container query - Card component applies opacity class
      let cardElement = container.querySelector('div[class*="opacity"]');
      
      expect(cardElement).toBeTruthy();
      if (!cardElement) return; // Type guard
      
      // Check that pending task has full opacity class
      expect(cardElement).toHaveClass('opacity-100');
      
      // Rerender with completed task
      rerender(<TaskCard task={mockCompletedTask} />);
      
      // Find the Card element again after rerender
      cardElement = container.querySelector('div[class*="opacity"]');
      
      expect(cardElement).toBeTruthy();
      if (!cardElement) return; // Type guard
      
      // Check that completed task has reduced opacity class
      expect(cardElement).toHaveClass('opacity-60');
    });

    it('should show line-through style for completed tasks', () => {
      render(<TaskCard task={mockCompletedTask} />);
      
      const title = screen.getByText('Completed task');
      expect(title).toHaveClass('line-through');
    });
  });

  it('should render task description', () => {
    render(<TaskCard task={mockTask} />);
    expect(screen.getByText('Test task description')).toBeInTheDocument();
  });

  it('should display due date when provided', () => {
    render(<TaskCard task={mockTask} />);
    expect(screen.getByText(/due:/i)).toBeInTheDocument();
  });

  it('should display assignee information when provided', () => {
    render(<TaskCard task={mockTask} />);
    expect(screen.getByText(/assigned to:/i)).toBeInTheDocument();
  });

  it('should display task with different descriptions', () => {
    const taskWithDifferentDescription: Task = {
      ...mockTask,
      description: 'Another task description',
    };
    
    render(<TaskCard task={taskWithDifferentDescription} />);
    expect(screen.getByText('Another task description')).toBeInTheDocument();
  });
});
