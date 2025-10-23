// frontend/__tests__/AppHeader.test.tsx
import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import AppHeader from '../app/components/AppHeader';
import { useAuthStore } from '../app/store/useAuthStore';

// Mock del router
const mockPush = jest.fn();
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
}));

// Mock del store
jest.mock('../app/store/useAuthStore');

const mockUseAuthStore = useAuthStore as unknown as jest.Mock;

describe('AppHeader', () => {
  const mockHandleLogout = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
    mockUseAuthStore.mockReturnValue({
      currentUser: { name: 'John Doe', email: 'john@example.com' },
      handleLogout: mockHandleLogout,
    });
  });

  it('renderiza el nombre del usuario', () => {
    render(<AppHeader />);
    expect(screen.getByText('John Doe')).toBeInTheDocument();
  });

  it('contiene link a Dashboard', () => {
    render(<AppHeader />);
    const dashboardLink = screen.getAllByRole('link').find(
      link => link.getAttribute('href') === '/dashboard'
    );
    expect(dashboardLink).toBeInTheDocument();
  });

  it('contiene link a Chat', () => {
    render(<AppHeader />);
    const chatLink = screen.getAllByRole('link').find(
      link => link.getAttribute('href') === '/chat'
    );
    expect(chatLink).toBeInTheDocument();
  });

  it('contiene botón Dashboard en navegación', () => {
    render(<AppHeader />);
    const dashboardButton = screen.getByRole('button', { name: /dashboard/i });
    expect(dashboardButton).toBeInTheDocument();
  });

  it('contiene botón Chat en navegación', () => {
    render(<AppHeader />);
    const chatButton = screen.getByRole('button', { name: /chat/i });
    expect(chatButton).toBeInTheDocument();
  });

  it('llama a handleLogout cuando se hace click en Logout', () => {
    render(<AppHeader />);
    const logoutButton = screen.getByRole('button', { name: /cerrar sesión/i });
    fireEvent.click(logoutButton);
    expect(mockHandleLogout).toHaveBeenCalledTimes(1);
  });

  it('renderiza el logo con link a /dashboard', () => {
    render(<AppHeader />);
    const logoLink = screen.getByText('LOGO').closest('a');
    expect(logoLink).toHaveAttribute('href', '/dashboard');
  });

  it('aplica clases de accesibilidad correctas', () => {
    render(<AppHeader />);
    const logoutButton = screen.getByRole('button', { name: /cerrar sesión/i });
    expect(logoutButton).toHaveAttribute('aria-label', 'Cerrar sesión');
  });
});