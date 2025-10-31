# Guía para Corregir el Frontend - Dashboard no Muestra Tareas Planificadas

## Problema Identificado

El backend está funcionando correctamente:
- ✅ Las tareas se crean con las fechas correctas
- ✅ El endpoint `/users/me/tasks/today` retorna las tareas correctamente
- ✅ Las tareas tienen `assignee_id=None` (sin asignar)

El frontend **NO** está mostrando las tareas en el dashboard.

## Verificaciones Necesarias

### 1. Verificar el Endpoint Usado

El frontend debe usar el endpoint **correcto**:

✅ **CORRECTO**: `/users/me/tasks/today`
- Incluye tareas asignadas al usuario (`assignee_id == user_id`)
- Incluye tareas sin asignar (`assignee_id == None`)
- Incluye tareas recurrentes que tocan hoy
- Usa zona horaria de Chile

❌ **INCORRECTO**: `/users/me/today-briefing`
- Solo incluye tareas asignadas directamente al usuario
- **NO** incluye tareas sin asignar (`assignee_id == None`)
- Por lo tanto, NO mostrará las tareas planificadas

**Acción**: Buscar en el código del frontend dónde se hace el fetch de las tareas y verificar que use `/users/me/tasks/today`.

### 2. Verificar el Código del Dashboard

Buscar el componente del dashboard (probablemente `frontend/app/dashboard/page.tsx` o similar) y verificar:

#### A. URL del Endpoint

```typescript
// ❌ INCORRECTO
const response = await fetch('/users/me/today-briefing', { ... });

// ✅ CORRECTO
const response = await fetch('/users/me/tasks/today', { ... });
```

#### B. Refresh Después de Planificar

Verificar que después de completar la planificación en el chat, el dashboard se refresque o recargue los datos:

```typescript
// Opción 1: Refresh automático después de planificar
useEffect(() => {
  // Refrescar tareas después de planificar
  if (planningCompleted) {
    fetchTasks();
  }
}, [planningCompleted]);

// Opción 2: Refrescar manualmente cuando vuelves al dashboard
useEffect(() => {
  fetchTasks();
}, [router.pathname]); // Refrescar al cambiar de ruta

// Opción 3: Polling periódico (si es necesario)
useEffect(() => {
  const interval = setInterval(() => {
    fetchTasks();
  }, 30000); // Refrescar cada 30 segundos
  return () => clearInterval(interval);
}, []);
```

#### C. Manejo de la Respuesta

Verificar que se procesen correctamente las tareas recibidas:

```typescript
// Verificar que no se filtren las tareas con assignee_id === null
const tasks = response.data;
// NO hacer esto:
// const filteredTasks = tasks.filter(t => t.assignee_id === currentUser.id);
// Las tareas con assignee_id === null DEBEN mostrarse
```

#### D. Renderizado de Tareas

Verificar que se rendericen todas las tareas retornadas:

```typescript
{tasks && tasks.length > 0 ? (
  tasks.map(task => (
    <TaskComponent key={task.id} task={task} />
  ))
) : (
  <EmptyState />
)}
```

### 3. Verificar el Estado del Usuario

Si el dashboard muestra "Weekly Planning Pending", verificar que se use el campo correcto del usuario:

```typescript
// Verificar que el schema del usuario incluya los campos nuevos
interface User {
  id: number;
  name: string;
  email: string;
  // ... otros campos
  weekly_planning_completed?: boolean;  // ✅ Debe estar presente
  last_planning_offer_date?: string;    // ✅ Debe estar presente
}

// Para mostrar el banner de planificación pendiente:
{!user.weekly_planning_completed && (
  <PlanningPendingBanner />
)}
```

## Archivos del Frontend a Revisar

1. **Dashboard Component**: 
   - `frontend/app/dashboard/page.tsx` o similar
   - Buscar el fetch de tareas
   - Verificar el endpoint usado

2. **API Service/Client**:
   - `frontend/lib/api.ts` o similar
   - Buscar funciones que obtengan las tareas
   - Verificar que usen el endpoint correcto

3. **Types/Models**:
   - `frontend/app/models/*.ts` o similar
   - Verificar que el modelo `User` incluya `weekly_planning_completed` y `last_planning_offer_date`
   - Verificar que el modelo `Chore` incluya todos los campos necesarios

4. **Chat Component**:
   - `frontend/app/chat/page.tsx` o similar
   - Verificar si dispara un refresh del dashboard después de planificar

## Correcciones Probables

### Corrección 1: Cambiar el Endpoint

Si el frontend usa `/users/me/today-briefing`, cambiar a `/users/me/tasks/today`:

```typescript
// ANTES
const response = await fetch(`${API_URL}/users/me/today-briefing`, {
  credentials: 'include',
});

// DESPUÉS
const response = await fetch(`${API_URL}/users/me/tasks/today`, {
  credentials: 'include',
});
```

### Corrección 2: Agregar Refresh Después de Planificar

Si el dashboard no refresca automáticamente:

```typescript
// En el componente del Chat, después de completar planificación:
const handlePlanningComplete = async () => {
  // ... lógica de planificación
  
  // Notificar al dashboard que refresque
  window.dispatchEvent(new Event('tasks-refresh'));
  
  // O usar un contexto global/estado compartido
  setTasksNeedRefresh(true);
};

// En el Dashboard:
useEffect(() => {
  const handleRefresh = () => {
    fetchTasks();
  };
  
  window.addEventListener('tasks-refresh', handleRefresh);
  return () => window.removeEventListener('tasks-refresh', handleRefresh);
}, []);
```

### Corrección 3: Actualizar el Schema del Usuario

Si el frontend no tiene los campos nuevos:

```typescript
// En el modelo/interface del Usuario:
export interface User {
  id: number;
  name: string;
  email: string;
  family_id: number;
  status: string;
  onboarding_step: string;
  created_at: string;
  weekly_planning_completed?: boolean;      // ✅ AGREGAR
  last_planning_offer_date?: string | null; // ✅ AGREGAR
}
```

## Test Manual

Para verificar que funciona:

1. **Abrir las herramientas de desarrollador** (F12)
2. **Ir a la pestaña Network**
3. **Planificar tareas semanales** en el chat
4. **Ir al dashboard**
5. **Verificar la petición**:
   - Debe ser a `/users/me/tasks/today`
   - Debe retornar las tareas planificadas
6. **Verificar la respuesta JSON**:
   ```json
   [
     {
       "id": 48,
       "description": "barrer la terraza",
       "due_date": "2025-10-30",
       "status": "pending",
       "assignee_id": null,
       "is_recurrent": false
     },
     ...
   ]
   ```

## Resumen

✅ **Backend funcionando correctamente**
- Endpoint: `/users/me/tasks/today` ✅
- Tareas creadas: ✅
- Tareas retornadas: ✅

❌ **Frontend necesita corrección**:
- Verificar endpoint usado
- Agregar refresh después de planificar
- Actualizar schema del usuario
- No filtrar tareas con `assignee_id === null`

