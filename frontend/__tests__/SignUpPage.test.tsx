// frontend/__tests__/SignupPage.test.tsx

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import SignupPage from '../app/signup/page'; // Ajusta la ruta si es necesario

// Mock del router de Next.js
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
  }),
}));

// Mock global de la función fetch
global.fetch = jest.fn();

describe('SignupPage', () => {
  // Limpiamos los mocks después de cada test para asegurar que estén aislados
  beforeEach(() => {
    (fetch as jest.Mock).mockClear();
  });

  it('renderiza correctamente los campos del formulario de registro', () => {
    render(<SignupPage />);
    
    expect(screen.getByLabelText(/Name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/E-mail/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Password/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Sign Up/i })).toBeInTheDocument();
  });

  it('llama a la API con los datos correctos cuando el usuario se registra', async () => {
    // 1. Mock de una respuesta exitosa de la API
    (fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ id: 1, name: 'Test User', email: 'test@example.com' }),
    });

    render(<SignupPage />);

    // 2. Simular que el usuario llena el formulario
    fireEvent.change(screen.getByLabelText(/Name/i), { target: { value: 'Test User' } });
    fireEvent.change(screen.getByLabelText(/E-mail/i), { target: { value: 'test@example.com' } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: 'password123' } });

    // 3. Simular el clic en el botón de registro
    fireEvent.click(screen.getByRole('button', { name: /Sign Up/i }));

    // 4. Verificar que la función fetch fue llamada correctamente
    await waitFor(() => {
      expect(fetch).toHaveBeenCalledWith('/api/users/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          name: 'Test User',
          email: 'test@example.com',
          password: 'password123',
        }),
      });
    });
  });
});