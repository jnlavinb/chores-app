// frontend/__tests__/SignupPage.test.tsx

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import SignupPage from '../app/signup/page';

// Mock del router para poder espiar la función 'push'
const mockPush = jest.fn();
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
}));

// Mock global de la función fetch
global.fetch = jest.fn();

describe('SignupPage', () => {
  beforeEach(() => {
    (fetch as jest.Mock).mockClear();
    mockPush.mockClear();
  });

  it('renderiza correctamente los campos del formulario de registro', () => {
    render(<SignupPage />);
    
    expect(screen.getByLabelText(/Name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/E-mail/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Password/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Create Account/i })).toBeInTheDocument();
  });

  it('llama a la API y redirige con el parámetro correcto en un registro exitoso', async () => {
    (fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ id: 1, name: 'Test User', email: 'test@example.com' }),
    });

    render(<SignupPage />);

    fireEvent.change(screen.getByLabelText(/Name/i), { target: { value: 'Test User' } });
    fireEvent.change(screen.getByLabelText(/E-mail/i), { target: { value: 'test@example.com' } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: 'password123' } });

    fireEvent.click(screen.getByRole('button', { name: /Create Account/i }));

    // Verificamos que la API fue llamada
    await waitFor(() => {
      expect(fetch).toHaveBeenCalledWith('/api/users/', expect.any(Object));
    });

    // Verificamos que la redirección ahora incluye el parámetro de éxito
    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith('/login?signup=success');
    });
  });
});