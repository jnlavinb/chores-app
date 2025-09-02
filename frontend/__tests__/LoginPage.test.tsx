// frontend/__tests__/LoginPage.test.tsx

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
// Importamos el componente correcto que estamos probando
import LoginForm from '../app/login/LoginForm';

// Mock del router y AHORA TAMBIÉN de useSearchParams
const mockPush = jest.fn();
const mockGet = jest.fn(); // Mock para la función 'get' de searchParams
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
  useSearchParams: () => ({
    get: mockGet, // Le decimos a Jest que 'get' es una función mock
  }),
}));

global.fetch = jest.fn();

describe('LoginPage', () => {
  beforeEach(() => {
    (fetch as jest.Mock).mockClear();
    mockPush.mockClear();
    mockGet.mockClear(); // Limpiamos el mock de searchParams también
  });

  it('renderiza los campos de email y password', () => {
    render(<LoginForm />);
    expect(screen.getByLabelText(/e-mail/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /login/i })).toBeInTheDocument();
  });

  it('muestra el mensaje de éxito si el parámetro signup=success está en la URL', () => {
    // Simulamos que la URL tiene el parámetro
    mockGet.mockReturnValue('success');

    render(<LoginForm />);
    
    // Verificamos que el mensaje de éxito es visible
    expect(screen.getByText(/Account created successfully!/i)).toBeInTheDocument();
  });

  it('NO muestra el mensaje de éxito si el parámetro no está en la URL', () => {
    // Simulamos que la URL NO tiene el parámetro
    mockGet.mockReturnValue(null);

    render(<LoginForm />);
    
    // Verificamos que el mensaje de éxito NO es visible
    expect(screen.queryByText(/Account created successfully!/i)).not.toBeInTheDocument();
  });

  it('llama a la API y redirige a /chat en un login exitoso', async () => {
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
});