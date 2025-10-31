# Test Plan - HU-43: Planificación Semanal Proactiva

## Objetivo
Validar que el sistema ofrece proactivamente la planificación semanal cada domingo para usuarios administradores, y que la planificación funciona correctamente.

## Configuración Inicial

### Prerrequisitos
- [ ] Tener al menos un usuario administrador creado
- [ ] Tener al menos 2-3 tareas recurrentes configuradas en la familia
- [ ] El usuario administrador debe estar autenticado
- [ ] La base de datos debe estar limpia (o conocer el estado actual)

### Configurar Zona Horaria para Testing
**IMPORTANTE**: Los tests deben ejecutarse considerando que el sistema usa la zona horaria "America/Santiago" (Chile).

---

## Test Cases

### TC1: Oferta Proactiva en Domingo
**Objetivo**: Verificar que el sistema ofrece planificación el domingo para la semana siguiente.

**Precondiciones**:
- Usuario administrador autenticado
- Al menos 2 tareas recurrentes configuradas
- Es domingo en Chile (simular si es necesario)
- `weekly_planning_completed = False`
- `last_planning_offer_date != hoy`

**Pasos**:
1. Ingresar al chat como administrador
2. Enviar cualquier mensaje (ej: "hola")

**Resultado Esperado**:
- ✅ El sistema muestra el mensaje: "¡Hola! ¿Quieres que planifiquemos las tareas de la semana?"
- ✅ Aparecen botones: "Sí, empecemos" / "Ahora no"
- ✅ El estado cambia a `WEEKLY_PLANNING_STARTED`
- ✅ Se registra `last_planning_offer_date = hoy`

**Comentarios**: 
- Si no es domingo en Chile, simular cambiando la fecha del sistema o usando mocks en los tests unitarios.

---

### TC2: Oferta No Aparece si No Es Domingo
**Objetivo**: Verificar que NO se ofrece planificación en días que no son domingo.

**Precondiciones**:
- Usuario administrador autenticado
- Al menos 2 tareas recurrentes configuradas
- Es LUNES-SÁBADO en Chile (simular si es necesario)
- `weekly_planning_completed = False`

**Pasos**:
1. Ingresar al chat como administrador (en un día que NO sea domingo)
2. Enviar cualquier mensaje (ej: "hola")

**Resultado Esperado**:
- ✅ NO aparece la oferta proactiva
- ✅ El chat responde normalmente (ej: "¡Hola, [nombre]! ¿En qué puedo ayudarte hoy?")
- ✅ El estado permanece en `IDLE`

---

### TC3: Oferta Solo para Administradores
**Objetivo**: Verificar que solo los administradores reciben la oferta proactiva.

**Precondiciones**:
- Usuario NO administrador autenticado
- Es domingo en Chile
- La familia tiene tareas recurrentes

**Pasos**:
1. Ingresar al chat como usuario NO administrador
2. Enviar cualquier mensaje (ej: "hola")

**Resultado Esperado**:
- ✅ NO aparece la oferta proactiva
- ✅ El chat responde normalmente
- ✅ El estado permanece en `IDLE`

---

### TC4: Oferta Diaria (Máximo 1 vez al día)
**Objetivo**: Verificar que la oferta aparece solo una vez por día hasta completar.

**Precondiciones**:
- Usuario administrador autenticado
- Es domingo en Chile
- `weekly_planning_completed = False`
- `last_planning_offer_date = HOY` (ya se ofreció hoy)

**Pasos**:
1. Ingresar al chat
2. Enviar un mensaje (ej: "hola")
3. Enviar otro mensaje (ej: "qué tareas hay")

**Resultado Esperado**:
- ✅ La oferta aparece solo en el primer mensaje del día
- ✅ En mensajes posteriores del mismo día, NO aparece la oferta
- ✅ El chat responde normalmente a otros mensajes

---

### TC5: Oferta Persiste Hasta Completar
**Objetivo**: Verificar que la oferta se repite diariamente hasta que se complete la planificación.

**Precondiciones**:
- Usuario administrador autenticado
- Es domingo en Chile
- `weekly_planning_completed = False`
- `last_planning_offer_date = AYER` (o NULL)

**Pasos**:
1. Día 1: Ingresar al chat → aparece oferta → rechazar ("Ahora no")
2. Día 2: Ingresar al chat → aparece oferta nuevamente → rechazar ("Ahora no")
3. Día 3: Ingresar al chat → aparece oferta nuevamente

**Resultado Esperado**:
- ✅ La oferta aparece cada día hasta completar
- ✅ Si se rechaza, el sistema responde: "No hay problema. Te volveré a preguntar mañana."
- ✅ Al día siguiente, la oferta aparece nuevamente

---

### TC6: Aceptar Planificación - Flujo Completo
**Objetivo**: Verificar el flujo completo cuando el usuario acepta planificar.

**Precondiciones**:
- Usuario administrador autenticado
- Al menos 3 tareas recurrentes configuradas
- Es domingo en Chile (o cualquier día para planificar semana actual)
- Se muestra la oferta proactiva

**Pasos**:
1. Aceptar oferta: Click en "Sí, empecemos"
2. Para la primera tarea: Seleccionar "Sí, repetir esta semana"
3. Seleccionar días: Seleccionar múltiples días (ej: Jueves, Viernes, Sábado, Domingo)
4. Para la segunda tarea: Seleccionar "Sí, repetir esta semana"
5. Seleccionar días: Seleccionar otros días (ej: Lunes, Miércoles)
6. Para la tercera tarea: Seleccionar "No, saltar esta semana"
7. Continuar hasta completar

**Resultado Esperado**:
- ✅ El flujo avanza tarea por tarea
- ✅ Se pueden seleccionar múltiples días para cada tarea
- ✅ Se pueden seleccionar TODOS los días disponibles (no solo domingo)
- ✅ Al completar, muestra: "¡Hemos terminado de configurar las tareas recurrentes para esta semana!"
- ✅ Se marca `weekly_planning_completed = True`
- ✅ Se crean las instancias de tareas con las fechas correctas
- ✅ El estado vuelve a `IDLE`

**VERIFICACIÓN CRÍTICA**: 
- ✅ Verificar que se pueden seleccionar TODOS los días de la semana, no solo domingo
- ✅ Si es domingo, deben aparecer Lunes-Domingo (semana siguiente)
- ✅ Si es otro día (ej: Jueves), deben aparecer Jueves-Domingo (semana actual)

---

### TC7: Rechazar Planificación
**Objetivo**: Verificar el comportamiento cuando se rechaza la oferta.

**Precondiciones**:
- Usuario administrador autenticado
- Es domingo en Chile
- Se muestra la oferta proactiva

**Pasos**:
1. Rechazar oferta: Click en "Ahora no"

**Resultado Esperado**:
- ✅ El sistema responde: "No hay problema. Te volveré a preguntar mañana. ¿En qué más puedo ayudarte?"
- ✅ El estado vuelve a `IDLE`
- ✅ `weekly_planning_completed` permanece en `False`
- ✅ `last_planning_offer_date = hoy` (ya no se ofrecerá hoy)

---

### TC8: Reset Automático en Lunes
**Objetivo**: Verificar que el flag se resetea automáticamente los lunes.

**Precondiciones**:
- Usuario administrador autenticado
- `weekly_planning_completed = True` (planificó la semana pasada)
- Es LUNES en Chile

**Pasos**:
1. Ingresar al chat
2. Enviar cualquier mensaje

**Resultado Esperado**:
- ✅ El sistema automáticamente resetea `weekly_planning_completed = False`
- ✅ El sistema está listo para una nueva semana de planificación
- ✅ No se ofrece planificación (porque no es domingo)

---

### TC9: Tareas Creadas Aparecen en Dashboard
**Objetivo**: Verificar que las tareas planificadas aparecen en el dashboard.

**Precondiciones**:
- Se completó la planificación (TC6)
- Se crearon tareas para días específicos

**Pasos**:
1. Navegar al Dashboard
2. Revisar las tareas del día actual

**Resultado Esperado**:
- ✅ Las tareas planificadas aparecen en el dashboard
- ✅ Si hoy es uno de los días planificados, la tarea debe aparecer
- ✅ Las tareas aparecen sin asignar (assignee_id = None)
- ✅ Las tareas tienen el `due_date` correcto

---

### TC10: Banner de Planificación Pendiente
**Objetivo**: Verificar que el banner desaparece después de completar.

**Precondiciones**:
- Usuario administrador autenticado
- `weekly_planning_completed = False`
- Es domingo (o después de domingo sin planificar)

**Pasos**:
1. Antes de planificar: Revisar dashboard → debe mostrar banner "Weekly Planning Pending"
2. Completar planificación (TC6)
3. Revisar dashboard nuevamente

**Resultado Esperado**:
- ✅ Antes de planificar: Banner visible
- ✅ Después de planificar: Banner desaparece
- ✅ El campo `weekly_planning_completed` en el usuario debe ser `True`

---

### TC11: Planificación Manual (No Proactiva)
**Objetivo**: Verificar que aún se puede planificar manualmente.

**Precondiciones**:
- Usuario administrador autenticado
- No es domingo (o simplemente planificar manualmente)

**Pasos**:
1. Ingresar al chat
2. Escribir: "planificar tareas semanales"

**Resultado Esperado**:
- ✅ El sistema inicia el flujo de planificación
- ✅ El flujo funciona igual que la planificación proactiva
- ✅ Se pueden seleccionar todos los días disponibles

---

### TC12: Semana Lunes-Domingo
**Objetivo**: Verificar que la semana se trata correctamente como Lunes-Domingo.

**Precondiciones**:
- Usuario administrador autenticado
- Es DOMINGO en Chile (o simular)

**Pasos**:
1. Aceptar planificación proactiva
2. Para una tarea, seleccionar días
3. Verificar fechas creadas

**Resultado Esperado**:
- ✅ Si es domingo: Las tareas se crean para la semana SIGUIENTE (lunes-domingo siguiente)
- ✅ Si es lunes-sábado: Las tareas se crean para la semana ACTUAL restante (desde hoy hasta domingo)
- ✅ Las fechas son correctas según la lógica de semana Lunes-Domingo

---

### TC13: Sin Tareas Recurrentes
**Objetivo**: Verificar que no se ofrece planificación si no hay tareas recurrentes.

**Precondiciones**:
- Usuario administrador autenticado
- Es domingo en Chile
- NO hay tareas recurrentes en la familia

**Pasos**:
1. Ingresar al chat
2. Enviar cualquier mensaje

**Resultado Esperado**:
- ✅ NO aparece la oferta proactiva
- ✅ El sistema responde normalmente

---

## Checklist de Verificación Post-Testing

Después de ejecutar todos los tests, verificar:

### Backend
- [ ] `should_offer_planning()` retorna `True` solo cuando corresponde
- [ ] `get_remaining_week_days()` retorna TODOS los días disponibles (no solo domingo)
- [ ] `create_chore_instances_for_week()` crea tareas con fechas correctas
- [ ] `reset_weekly_planning_if_monday()` resetea el flag correctamente
- [ ] Los tests unitarios pasan

### Frontend
- [ ] El banner de planificación pendiente aparece/desaparece correctamente
- [ ] Las tareas aparecen en el dashboard
- [ ] El selector de días muestra TODOS los días disponibles
- [ ] Los botones de planificación funcionan correctamente

### Integración
- [ ] El flujo completo funciona end-to-end
- [ ] Las tareas creadas tienen los datos correctos en la base de datos
- [ ] El estado del usuario se actualiza correctamente

---

## Notas Importantes

1. **Zona Horaria**: Todos los cálculos de fecha usan "America/Santiago". Asegúrate de simular correctamente en tests.

2. **Día de la Semana**: 
   - `weekday()` en Python: Lunes=0, Martes=1, ..., Domingo=6
   - La semana es Lunes-Domingo

3. **Días Disponibles**: 
   - Si es domingo: Todos los días (Lunes-Domingo siguiente)
   - Si es otro día: Días restantes de la semana actual (desde hoy hasta domingo)

4. **Problema Conocido**: Si solo aparece "Domingo" en el selector, verificar que `get_remaining_week_days()` está funcionando correctamente.

---

## Cómo Ejecutar los Tests

### Tests Unitarios (Backend)
```bash
cd backend
pytest tests/test_planning_proactive.py -v
```

### Tests Manuales
1. Ejecutar el servidor backend y frontend
2. Seguir los test cases TC1-TC13 manualmente
3. Verificar la base de datos después de cada test importante

### Tests de Integración
```bash
cd backend
pytest tests/ -k planning -v
```

---

## Debugging

Si algo no funciona:

1. **Oferta no aparece**: 
   - Verificar que es domingo en Chile
   - Verificar que el usuario es administrador
   - Verificar `weekly_planning_completed` y `last_planning_offer_date`

2. **Solo aparece "Domingo"**:
   - Verificar `get_remaining_week_days()` en `agent_logic.py`
   - Verificar la indentación del bucle `for`
   - Verificar que `is_sunday_in_chile()` retorna el valor correcto

3. **Tareas no aparecen en dashboard**:
   - Verificar que el endpoint es `/users/me/tasks/today` (no `/users/me/today-briefing`)
   - Verificar que las tareas tienen `assignee_id = None` o `assignee_id = user_id`
   - Verificar que `due_date` es correcto
