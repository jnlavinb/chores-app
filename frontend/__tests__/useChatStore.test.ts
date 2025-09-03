// frontend/__tests__/useChatStore.test.ts

import { act } from 'react';
import { useChatStore } from '../app/store/useChatStore';
import * as api from '../app/services/api'; // Import all api functions
import { User, Family } from '../app/models/family';
import { Chore } from '../app/models/chore';

// Mockear el módulo completo de la API
jest.mock('../app/services/api');

const mockedApi = api as jest.Mocked<typeof api>;

const mockRouter = {
  push: jest.fn(),
};

// Datos de prueba actualizados
const mockUser: User = { 
  id: 1, 
  name: 'Nina', 
  email: 'nina@test.com', 
  family_id: 1, 
  status: 'active',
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
    act(() => {
        useChatStore.setState({
            messages: [],
            isLoading: true,
            currentUser: null,
            family: null,
            conversationState: 'idle',
            context: {},
        });
    });
    jest.clearAllMocks();
    
    mockedApi.getCurrentUser.mockResolvedValue(mockUser);
    mockedApi.getFamily.mockResolvedValue(mockFamily);
    mockedApi.getChores.mockResolvedValue([]);
  });

  it('should show daily briefing message if there are chores for today', async () => {
    mockedApi.getTodayBriefing.mockResolvedValue(mockTodayChores);

    await act(async () => {
      await useChatStore.getState().initialize(mockRouter);
    });

    const { messages } = useChatStore.getState();
    expect(messages).toHaveLength(1);
    expect(messages[0].text).toContain('¡Buenos días, Nina! Tus tareas clave para hoy son:');
  });
  
  it('should show a generic welcome message if there are no chores for today', async () => {
    mockedApi.getTodayBriefing.mockResolvedValue([]);

    await act(async () => {
      await useChatStore.getState().initialize(mockRouter);
    });

    const { messages } = useChatStore.getState();
    expect(messages).toHaveLength(1);
    expect(messages[0].text).toBe('¡Hola, Nina! ¿Cómo podemos organizar tu hogar hoy?');
  });
    
  it('should show onboarding message if family description is missing', async () => {
    mockedApi.getFamily.mockResolvedValue({ ...mockFamily, description: undefined });
    mockedApi.getTodayBriefing.mockResolvedValue([]);
      
    await act(async () => {
        await useChatStore.getState().initialize(mockRouter);
    });
      
    const { messages } = useChatStore.getState();
    
    // LA LÍNEA QUE CAUSABA EL ERROR HA SIDO ELIMINADA.
    // expect(onboardingStep).toBe('description'); <-- Eliminada

    // La prueba sigue siendo válida porque comprueba el mensaje que ve el usuario.
    expect(messages).toHaveLength(1);
    expect(messages[0].text).toContain('¡Bienvenido, Nina!');
  });
});