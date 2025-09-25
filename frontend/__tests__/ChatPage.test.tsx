// frontend/__tests__/ChatPage.test.tsx

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import ChatPage from '../app/chat/page';
import { useAuthStore } from '../app/store/useAuthStore';
import { useMessageStore } from '../app/store/useMessageStore';
import { sendMessage } from '../app/services/api';

// Mock de los módulos y stores
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
  }),
}));

jest.mock('../app/services/api');
const mockedSendMessage = sendMessage as jest.Mock;

// Mock de los stores de Zustand
const mockInitializeSession = jest.fn();
const mockHandleLogout = jest.fn();
const mockHandleSendMessage = jest.fn();
const mockInitializeMessages = jest.fn();

const initialAuthState = useAuthStore.getState();
const initialMessageState = useMessageStore.getState();

beforeEach(() => {
  // Limpiar mocks antes de cada test
  jest.clearAllMocks();

  // Resetear stores a su estado inicial
  useAuthStore.setState(initialAuthState, true);
  useMessageStore.setState(initialMessageState, true);

  // Sobrescribir las implementaciones de los stores para el test
  useAuthStore.setState({
    currentUser: { id: 1, name: 'Test User', email: 'test@test.com', family_id: 1, onboarding_step: 'completed', created_at: '' },
    isLoading: false,
    initializeSession: mockInitializeSession,
    handleLogout: mockHandleLogout,
  });

  useMessageStore.setState({
    handleSendMessage: mockHandleSendMessage,
    initializeMessages: mockInitializeMessages,
  });
});

describe('ChatPage Quick Replies', () => {
  it('NO renderiza botones si la API no los envía', () => {
    // 1. Arrange: Estado inicial sin quickReplies
    useMessageStore.setState({ messages: [{ text: 'Hello', sender: 'agent', timestamp: 1 }], quickReplies: [] });

    render(<ChatPage />);
    
    // 2. Assert: No debe encontrar ningún botón con los roles que usamos
    expect(screen.queryByRole('button', { name: 'Sí' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'No' })).not.toBeInTheDocument();
    // El input debe estar habilitado
    expect(screen.getByPlaceholderText(/type your message/i)).toBeEnabled();
  });

  it('renderiza botones y deshabilita el input cuando la API los envía', () => {
    // 1. Arrange: Simulamos un estado con quickReplies
    const replies = ['Sí, mover a mañana', 'No, cancelar'];
    useMessageStore.setState({ messages: [{ text: '¿Seguro?', sender: 'agent', timestamp: 1 }], quickReplies: replies });
    
    render(<ChatPage />);

    // 2. Assert: Los botones deben estar en el documento
    expect(screen.getByRole('button', { name: 'Sí, mover a mañana' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'No, cancelar' })).toBeInTheDocument();

    // El input de texto y el botón de envío deben estar deshabilitados
    expect(screen.getByPlaceholderText(/select an option above/i)).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Send' })).toBeDisabled();
  });

  it('llama a handleSendMessage con el valor del botón al hacer clic', async () => {
    // 1. Arrange: Preparamos el estado con botones
    const replies = ['Confirmar'];
    useMessageStore.setState({ messages: [{ text: '¿Ok?', sender: 'agent', timestamp: 1 }], quickReplies: replies });

    render(<ChatPage />);

    // 2. Act: El usuario hace clic en el botón
    const confirmButton = screen.getByRole('button', { name: 'Confirmar' });
    fireEvent.click(confirmButton);

    // 3. Assert: La función del store debe ser llamada con el texto del botón
    await waitFor(() => {
      expect(mockHandleSendMessage).toHaveBeenCalledWith('Confirmar');
    });
    expect(mockHandleSendMessage).toHaveBeenCalledTimes(1);
  });
});