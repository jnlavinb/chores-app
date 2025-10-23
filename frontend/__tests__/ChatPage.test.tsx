// frontend/__tests__/ChatPage.test.tsx

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import ChatPage from '../app/chat/page';
import { useAuthStore } from '../app/store/useAuthStore';
import { useMessageStore } from '../app/store/useMessageStore';
import { User } from '../app/models/family';

// Mockear los stores de Zustand por completo
jest.mock('../app/store/useAuthStore');
jest.mock('../app/store/useMessageStore');

// Mockear el router de Next.js
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
  }),
}));

// [CORRECCIÓN] Castear los hooks a mocks de Jest a través de 'unknown' para satisfacer a TypeScript
const mockedUseAuthStore = useAuthStore as unknown as jest.Mock;
const mockedUseMessageStore = useMessageStore as unknown as jest.Mock;

describe('ChatPage', () => {
  const mockUser: User = {
    id: 1,
    name: 'Test User',
    email: 'test@user.com',
    family_id: 1,
    onboarding_step: 'completed',
    created_at: new Date().toISOString(),
  };

  // Mock de la función que queremos espiar
  const handleSendMessageMock = jest.fn();

  beforeEach(() => {
    // Limpiar todos los mocks antes de cada test
    jest.clearAllMocks();
  });

  it('debería mostrar el estado de "Cargando..." correctamente', () => {
    // Arrange: Simular el estado de carga, proveyendo un mock completo del estado
    mockedUseAuthStore.mockReturnValue({
      currentUser: null,
      isLoading: true,
      initializeSession: jest.fn(),
      handleLogout: jest.fn(),
    });
    mockedUseMessageStore.mockReturnValue({
      messages: [],
      isAwaitingButtonInput: false,
      handleSendMessage: handleSendMessageMock,
      initializeMessages: jest.fn(),
      resetMessages: jest.fn(),
      addMessage: jest.fn(),
    });

    render(<ChatPage />);
    
    // Assert: Verificar que el texto de carga está visible
    expect(screen.getByText('Cargando...')).toBeInTheDocument();
  });

  it('debería renderizar el chat, los mensajes y el input cuando la carga ha finalizado', () => {
    // Arrange: Simular el estado final (ya cargado) con un mock completo
    mockedUseAuthStore.mockReturnValue({
      currentUser: mockUser,
      isLoading: false,
      initializeSession: jest.fn(),
      handleLogout: jest.fn(),
    });
    mockedUseMessageStore.mockReturnValue({
      messages: [{ text: 'Hola Agente', sender: 'agent', timestamp: Date.now() }],
      isAwaitingButtonInput: false,
      handleSendMessage: handleSendMessageMock,
      initializeMessages: jest.fn(),
      resetMessages: jest.fn(),
      addMessage: jest.fn(),
    });
    
    render(<ChatPage />);

    // Assert: Verificar que todos los elementos esperados están en pantalla
    // NOTA: Ya no verificamos el header "¡Hola, Test User!" porque fue eliminado en HT-52
    // El header ahora viene del AppHeader compartido
    expect(screen.getByText('Hola Agente')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('Escribe tu mensaje...')).toBeEnabled();
  });

  it('debería llamar a handleSendMessage al enviar el formulario', async () => {
    // Arrange: Simular estado cargado con un mock completo
    mockedUseAuthStore.mockReturnValue({
      currentUser: mockUser,
      isLoading: false,
      initializeSession: jest.fn(),
      handleLogout: jest.fn(),
    });
    mockedUseMessageStore.mockReturnValue({
      messages: [],
      isAwaitingButtonInput: false,
      handleSendMessage: handleSendMessageMock,
      initializeMessages: jest.fn(),
      resetMessages: jest.fn(),
      addMessage: jest.fn(),
    });
    
    render(<ChatPage />);

    const input = screen.getByPlaceholderText('Escribe tu mensaje...');
    const sendButton = screen.getByText('Enviar');

    // Act: El usuario escribe y envía un mensaje
    fireEvent.change(input, { target: { value: 'Mi mensaje de prueba' } });
    fireEvent.click(sendButton);

    // Assert: Verificar que la función mockeada del store fue llamada
    await waitFor(() => {
        expect(handleSendMessageMock).toHaveBeenCalledWith('Mi mensaje de prueba');
    });
  });
});