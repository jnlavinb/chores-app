// frontend/__tests__/useChatStore.test.ts

import { act } from '@testing-library/react';
import { useChatStore } from '../app/store/useChatStore';
import * as api from '../app/services/api';
import { User } from '../app/models/family';

// Mockeamos todo el módulo de la API para controlar sus funciones
jest.mock('../app/services/api');
const mockedApi = api as jest.Mocked<typeof api>;

// Mock del router (necesario para las funciones del store)
const mockRouter = {
  push: jest.fn(),
};

const mockUser: User = { id: 1, name: 'Test User', email: 'test@test.com', family_id: 1, created_at: '', status: 'active' };

describe('useChatStore (Refactored)', () => {
  
  beforeEach(() => {
    // Reseteamos el estado del store y los mocks antes de cada test
    act(() => {
        // Hacemos un reset manual al estado inicial conocido
        useChatStore.setState({
            isLoading: true,
            currentUser: null,
            messages: [],
            pendingChores: [],
        });
    });
    jest.clearAllMocks();
  });

  it('initialize debe llamar a las APIs correctas y establecer el estado inicial', async () => {
    // Arrange: Preparamos los mocks para que devuelvan datos de prueba
    const initialMessage = "Welcome back, Test User!";
    mockedApi.getCurrentUser.mockResolvedValue(mockUser);
    mockedApi.getChatInit.mockResolvedValue({ initial_message: initialMessage });

    // Act: Ejecutamos la acción de inicialización
    await act(async () => {
      await useChatStore.getState().initialize(mockRouter);
    });

    // Assert: Verificamos que las APIs fueron llamadas y el estado se actualizó
    const state = useChatStore.getState();
    expect(mockedApi.getCurrentUser).toHaveBeenCalledTimes(1);
    expect(mockedApi.getChatInit).toHaveBeenCalledTimes(1);
    expect(state.currentUser?.name).toBe('Test User');
    expect(state.messages).toHaveLength(1);
    expect(state.messages[0].text).toBe(initialMessage);
    expect(state.isLoading).toBe(false);
  });

  it('handleSendMessage debe enviar el mensaje al backend y mostrar la respuesta', async () => {
    // Arrange
    const userInput = 'Hello, agent!';
    const agentResponse = 'Hello back from the server!';
    mockedApi.sendMessageToChat.mockResolvedValue(agentResponse);

    // Act
    await act(async () => {
      await useChatStore.getState().handleSendMessage(userInput);
    });

    // Assert
    const state = useChatStore.getState();
    expect(mockedApi.sendMessageToChat).toHaveBeenCalledWith(userInput);
    expect(state.messages).toHaveLength(2); // Mensaje del usuario + respuesta del agente
    expect(state.messages[0].text).toBe(userInput);
    expect(state.messages[0].sender).toBe('user');
    expect(state.messages[1].text).toBe(agentResponse);
    expect(state.messages[1].sender).toBe('agent');
  });
});