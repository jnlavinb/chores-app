// frontend/__tests__/useChatStore.test.ts

import { act } from 'react';
import { useChatStore } from '../app/store/useChatStore';
import * as api from '../app/services/api'; // Import all api functions
import { User, Family } from '../app/models/family'; // Import interfaces for typing
import { Chore } from '../app/models/chore';

// Mockear el módulo completo de la API
jest.mock('../app/services/api');

// Tipar los mocks para que TypeScript no se queje
const mockedApi = api as jest.Mocked<typeof api>;

// Mock del router para que no falle el test
const mockRouter = {
  push: jest.fn(),
};

// Datos de prueba
// FIX: Añadir la propiedad 'status' requerida por la interfaz User
const mockUser: User = { 
  id: 1, 
  name: 'Nina', 
  email: 'nina@test.com', 
  family_id: 1, 
  status: 'active', // <--- ESTA ES LA LÍNEA AÑADIDA
  created_at: new Date().toISOString() 
};

const mockFamily: Family = { 
  id: 1, 
  name: "Nina's Family", 
  users: [mockUser], 
  description: 'A lovely home', 
  created_at: new Date().toISOString() 
};

const mockTodayChores: Chore[] = [
  { id: 1, description: 'Sacar la basura', status: 'pending', family_id: 1, created_at: new Date().toISOString() },
  { id: 2, description: 'Pasear al perro', status: 'pending', family_id: 1, created_at: new Date().toISOString() },
];

describe('useChatStore initialize', () => {

  beforeEach(() => {
    // Resetear el estado del store y los mocks antes de cada test
    act(() => {
        useChatStore.setState({
            messages: [],
            isLoading: true,
            currentUser: null,
            family: null,
            // ... resetea otros campos si es necesario
        });
    });
    jest.clearAllMocks();
    
    // Configurar mocks por defecto para la mayoría de los tests
    mockedApi.getCurrentUser.mockResolvedValue(mockUser);
    mockedApi.getFamily.mockResolvedValue(mockFamily);
    mockedApi.getChores.mockResolvedValue([]);
  });

  it('AC: should show daily briefing message if there are chores for today', async () => {
    // Arrange: Mockear la respuesta de getTodayBriefing para este test específico
    mockedApi.getTodayBriefing.mockResolvedValue(mockTodayChores);

    // Act: Llamar a la acción initialize
    await act(async () => {
      await useChatStore.getState().initialize(mockRouter);
    });

    // Assert: Verificar que el primer mensaje es el briefing
    const { messages } = useChatStore.getState();
    expect(messages).toHaveLength(1);
    expect(messages[0].sender).toBe('agent');
    expect(messages[0].text).toContain('¡Buenos días, Nina! Tus tareas clave para hoy son:');
    expect(messages[0].text).toContain('- Sacar la basura');
    expect(messages[0].text).toContain('- Pasear al perro');
  });
  
  it('should show a generic welcome message if there are no chores for today', async () => {
    // Arrange: Mockear una respuesta vacía
    mockedApi.getTodayBriefing.mockResolvedValue([]);

    // Act
    await act(async () => {
      await useChatStore.getState().initialize(mockRouter);
    });

    // Assert
    const { messages } = useChatStore.getState();
    expect(messages).toHaveLength(1);
    expect(messages[0].sender).toBe('agent');
    expect(messages[0].text).toBe('¡Hola, Nina! ¿Cómo podemos organizar tu hogar hoy?');
  });
    
  it('should show onboarding message if family description is missing', async () => {
    // Arrange: Mockear familia sin descripción y sin tareas hoy
    mockedApi.getFamily.mockResolvedValue({ ...mockFamily, description: undefined });
    mockedApi.getTodayBriefing.mockResolvedValue([]);
      
    // Act
    await act(async () => {
        await useChatStore.getState().initialize(mockRouter);
    });
      
    // Assert
    const { messages, onboardingStep } = useChatStore.getState();
    expect(onboardingStep).toBe('description');
    expect(messages).toHaveLength(1);
    expect(messages[0].text).toContain('¡Bienvenido, Nina!');
  });
});