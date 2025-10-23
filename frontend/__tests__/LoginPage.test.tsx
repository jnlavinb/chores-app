// frontend/__tests__/LoginPage.test.tsx

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import LoginForm from '../app/login/LoginForm';

// Mock del router y useSearchParams
const mockPush = jest.fn();
const mockGet = jest.fn();
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
  useSearchParams: () => ({
    get: mockGet,
  }),
}));

global.fetch = jest.fn();

describe('LoginPage', () => {
  beforeEach(() => {
    (fetch as jest.Mock).mockClear();
    mockPush.mockClear();
    mockGet.mockClear();
  });

  it('renderiza los campos de email y password', () => {
    mockGet.mockReturnValue(null);
    render(<LoginForm />);
    
    expect(screen.getByLabelText(/e-mail/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /login/i })).toBeInTheDocument();
  });

  it('muestra el mensaje de éxito si el parámetro signup=success está en la URL', () => {
    mockGet.mockImplementation((param) => {
      if (param === 'signup') return 'success';
      return null;
    });

    render(<LoginForm />);
    
    expect(screen.getByText(/Account created successfully!/i)).toBeInTheDocument();
  });

  it('NO muestra el mensaje de éxito si el parámetro no está en la URL', () => {
    mockGet.mockReturnValue(null);

    render(<LoginForm />);
    
    expect(screen.queryByText(/Account created successfully!/i)).not.toBeInTheDocument();
  });

  it('redirige a /dashboard por defecto en un login exitoso sin redirect param', async () => {
    mockGet.mockReturnValue(null);
    
    (fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ message: 'Login successful' }),
    });

    render(<LoginForm />);

    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: 'test@example.com' } });
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'password123' } });
    fireEvent.click(screen.getByRole('button', { name: /login/i }));

    await waitFor(() => {
      expect(fetch).toHaveBeenCalledWith('/api/token', expect.any(Object));
    });

    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith('/dashboard');
    });
  });

  it('redirige a la ruta especificada en redirect param después del login exitoso', async () => {
    mockGet.mockImplementation((param) => {
      if (param === 'redirect') return '/chat';
      return null;
    });
    
    (fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ message: 'Login successful' }),
    });

    render(<LoginForm />);

    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: 'test@example.com' } });
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'password123' } });
    fireEvent.click(screen.getByRole('button', { name: /login/i }));

    await waitFor(() => {
      expect(fetch).toHaveBeenCalledWith('/api/token', expect.any(Object));
    });

    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith('/chat');
    });
  });

  it('deshabilita el botón y muestra "Logging in..." durante el proceso de login', async () => {
    mockGet.mockReturnValue(null);
    
    (fetch as jest.Mock).mockImplementation(() => 
      new Promise(resolve => setTimeout(() => resolve({ ok: true, json: async () => ({}) }), 100))
    );

    render(<LoginForm />);

    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: 'test@example.com' } });
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'password123' } });
    
    const button = screen.getByRole('button', { name: /login/i });
    fireEvent.click(button);

    await waitFor(() => {
      expect(screen.getByText(/logging in.../i)).toBeInTheDocument();
      expect(button).toBeDisabled();
    });
  });

  it('no envía el formulario cuando los campos están vacíos', () => {
    mockGet.mockReturnValue(null);
    render(<LoginForm />);

    const button = screen.getByRole('button', { name: /login/i });
    fireEvent.click(button);

    // El formulario tiene atributo 'required' en los inputs,
    // así que el navegador previene el submit automáticamente
    expect(fetch).not.toHaveBeenCalled();
  });
});