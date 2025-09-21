// frontend/__tests__/ErrorHandling.test.tsx

import { sendMessage } from '../app/services/api';
import { useErrorStore } from '../app/store/useErrorStore';

// Mockeamos la función fetch global para controlar su comportamiento
global.fetch = jest.fn();

// Guardamos el estado inicial del store para resetearlo entre tests
const initialStoreState = useErrorStore.getState();

describe('Manejo de Errores en api.ts', () => {
  
  beforeEach(() => {
    // Reseteamos el mock de fetch y el estado del store antes de cada prueba
    (fetch as jest.Mock).mockClear();
    useErrorStore.setState(initialStoreState);
  });

  it('debe establecer un error en useErrorStore cuando una llamada a fetch falla', async () => {
    const errorMessage = 'Network request failed';

    // 1. Arrange: Simulamos una respuesta fallida de fetch
    (fetch as jest.Mock).mockImplementationOnce(() =>
      Promise.reject(new Error(errorMessage))
    );

    // Verificamos el estado inicial
    expect(useErrorStore.getState().error).toBeNull();

    // 2. Act: Llamamos a una función de la API que ahora fallará
    const result = await sendMessage('test message');

    // 3. Assert:
    // La función debe devolver null en caso de fallo, como definimos en su contrato
    expect(result).toBeNull();
    // El store de errores ahora debe contener el mensaje de error
    expect(useErrorStore.getState().error).toBe("I'm having trouble connecting. Please try again."); 
  });

  it('no debe establecer un error cuando una llamada a fetch es exitosa', async () => {
    // 1. Arrange: Simulamos una respuesta exitosa
    (fetch as jest.Mock).mockImplementationOnce(() =>
      Promise.resolve({
        ok: true,
        json: () => Promise.resolve({ response: 'Success' }),
      })
    );
    
    // 2. Act: Llamamos a la función de la API
    await sendMessage('test message');

    // 3. Assert: El store de errores debe permanecer sin cambios (null)
    expect(useErrorStore.getState().error).toBeNull();
  });
});