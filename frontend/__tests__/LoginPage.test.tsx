// frontend/__tests__/LoginPage.test.tsx

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import LoginPage from '../app/login/page';

// Mock del router para poder espiar sus funciones
const mockPush = jest.fn();
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
}));

// Mock global de fetch
global.fetch = jest.fn();

describe('LoginPage', () => {
  beforeEach(() => {
    // Limpiamos los mocks antes de cada test
    (fetch as jest.Mock).mockClear();
    mockPush.mockClear();
  });

  it('renderiza los campos de email y password', () => {
    render(<LoginPage />);
    expect(screen.getByLabelText(/e-mail/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /login/i })).toBeInTheDocument();
  });

  it('muestra un error si los campos están vacíos', async () => {
    render(<LoginPage />);
    fireEvent.click(screen.getByRole('button', { name: /login/i }));
    expect(await screen.findByText(/both email and password are required/i)).toBeInTheDocument();
  });

  // --- NUEVO TEST AÑADIDO ---
  it('llama a la API y redirige a /chat en un login exitoso', async () => {
    // 1. Mock de una respuesta exitosa
    (fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ message: 'Login successful' }),
    });

    render(<LoginPage />);

    // 2. Simular llenado de formulario
    fireEvent.change(screen.getByLabelText(/e-mail/i), { target: { value: 'test@example.com' } });
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'password123' } });

    // 3. Simular clic en el botón
    fireEvent.click(screen.getByRole('button', { name: /login/i }));

    // 4. Verificar que fetch fue llamado con los datos correctos
    await waitFor(() => {
      expect(fetch).toHaveBeenCalledWith('/api/token', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({
          username: 'test@example.com',
          password: 'password123',
        }),
      });
    });

    // 5. Verificar que la redirección ocurrió
    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith('/chat');
    });
  });
});