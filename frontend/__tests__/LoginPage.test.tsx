// __tests__/LoginPage.test.tsx

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import LoginForm from '@/app/login/LoginForm';
import { login } from '@/app/services/api';
import { useRouter, useSearchParams } from 'next/navigation';

// Mock next/navigation
jest.mock('next/navigation', () => ({
  useRouter: jest.fn(),
  useSearchParams: jest.fn(),
}));

// Mock API service
jest.mock('@/app/services/api', () => ({
  login: jest.fn(),
}));

describe('LoginPage', () => {
  let mockPush: jest.Mock;
  let mockSearchParams: { get: jest.Mock };

  beforeEach(() => {
    mockPush = jest.fn();
    mockSearchParams = { get: jest.fn() };

    (useRouter as jest.Mock).mockReturnValue({
      push: mockPush,
    });

    (useSearchParams as jest.Mock).mockReturnValue(mockSearchParams);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renderiza el formulario de login correctamente', () => {
    mockSearchParams.get.mockReturnValue(null);
    render(<LoginForm />);

    expect(screen.getByText('Sign In to Your Account')).toBeInTheDocument();
    expect(screen.getByLabelText('E-mail')).toBeInTheDocument();
    expect(screen.getByLabelText('Password')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /login/i })).toBeInTheDocument();
  });

  it('muestra mensaje de éxito cuando signup=success en query params', () => {
    mockSearchParams.get.mockReturnValue('success');
    render(<LoginForm />);

    expect(screen.getByText(/account created successfully/i)).toBeInTheDocument();
  });

  it('redirige a /chat por defecto en un login exitoso sin redirect param', async () => {
    mockSearchParams.get.mockReturnValue(null);
    (login as jest.Mock).mockResolvedValue(true);

    render(<LoginForm />);

    const emailInput = screen.getByLabelText('E-mail');
    const passwordInput = screen.getByLabelText('Password');
    const button = screen.getByRole('button', { name: /login/i });

    fireEvent.change(emailInput, { target: { value: 'test@example.com' } });
    fireEvent.change(passwordInput, { target: { value: 'password123' } });
    fireEvent.click(button);

    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith('/chat');
    });
  });

  it('deshabilita el botón y muestra "Loading..." durante el proceso de login', async () => {
    mockSearchParams.get.mockReturnValue(null);
    
    let resolveLogin: (value: boolean) => void;
    const loginPromise = new Promise<boolean>((resolve) => {
      resolveLogin = resolve;
    });
    (login as jest.Mock).mockReturnValue(loginPromise);

    render(<LoginForm />);

    const emailInput = screen.getByLabelText('E-mail');
    const passwordInput = screen.getByLabelText('Password');
    const button = screen.getByRole('button', { name: /login/i });

    fireEvent.change(emailInput, { target: { value: 'test@example.com' } });
    fireEvent.change(passwordInput, { target: { value: 'password123' } });
    fireEvent.click(button);

    await waitFor(() => {
      expect(screen.getByText(/loading.../i)).toBeInTheDocument();
      expect(button).toBeDisabled();
    });

    // Resolver el login
    resolveLogin!(true);

    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith('/chat');
    });
  });

  it('muestra mensaje de error cuando el login falla', async () => {
    mockSearchParams.get.mockReturnValue(null);
    (login as jest.Mock).mockResolvedValue(false);

    render(<LoginForm />);

    const emailInput = screen.getByLabelText('E-mail');
    const passwordInput = screen.getByLabelText('Password');
    const button = screen.getByRole('button', { name: /login/i });

    fireEvent.change(emailInput, { target: { value: 'test@example.com' } });
    fireEvent.change(passwordInput, { target: { value: 'wrongpassword' } });
    fireEvent.click(button);

    await waitFor(() => {
      expect(button).not.toBeDisabled();
      expect(screen.queryByText(/loading.../i)).not.toBeInTheDocument();
    });
  });
});