#!/usr/bin/env python3
"""
Script de diagnóstico para verificar por qué las tareas planificadas no aparecen en el dashboard.
Ejecutar después de planificar tareas semanales.
"""

from app.database import SessionLocal
from app import models, crud
from app.date_utils import get_chile_date, get_current_week_start_in_chile
from datetime import date, timedelta

def diagnose_planning_issue():
    db = SessionLocal()
    
    try:
        print("=== DIAGNÓSTICO DE PLANIFICACIÓN ===\n")
        
        # 1. Verificar fecha actual
        today_chile = get_chile_date()
        today_normal = date.today()
        week_start = get_current_week_start_in_chile()
        
        print(f"1. FECHA ACTUAL:")
        print(f"   get_chile_date(): {today_chile} (weekday={today_chile.weekday()})")
        print(f"   date.today(): {today_normal} (weekday={today_normal.weekday()})")
        print(f"   ¿Diferencia?: {today_chile != today_normal}")
        print(f"   Lunes de esta semana: {week_start}")
        print()
        
        # 2. Obtener todas las familias y usuarios
        families = db.query(models.Family).all()
        print(f"2. FAMILIAS ENCONTRADAS: {len(families)}")
        
        for family in families:
            print(f"\n   Familia ID {family.id}: {family.name}")
            
            # Obtener usuarios de la familia
            users = db.query(models.User).filter(models.User.family_id == family.id).all()
            print(f"   Usuarios: {len(users)}")
            
            for user in users:
                is_admin = crud._is_admin(db, user)
                print(f"      - {user.name} ({user.email}) {'[ADMIN]' if is_admin else ''}")
            
            # 3. Verificar tareas de la familia
            print(f"\n   TAREAS DE LA FAMILIA:")
            all_chores = db.query(models.Chore).filter(
                models.Chore.family_id == family.id
            ).all()
            
            print(f"   Total de tareas: {len(all_chores)}")
            
            # Tareas de hoy
            chores_today = [c for c in all_chores if c.due_date == today_chile]
            print(f"   Tareas con due_date == {today_chile}: {len(chores_today)}")
            
            for chore in chores_today:
                print(f"      ✅ {chore.description} (id={chore.id}, status={chore.status}, assignee_id={chore.assignee_id}, is_recurrent={chore.is_recurrent})")
            
            # Tareas no recurrentes creadas recientemente
            non_recurrent = [c for c in all_chores if not c.is_recurrent]
            print(f"\n   Tareas NO recurrentes (planificadas): {len(non_recurrent)}")
            
            if non_recurrent:
                print("   Últimas 10 tareas no recurrentes:")
                for chore in sorted(non_recurrent, key=lambda x: x.created_at or x.due_date, reverse=True)[:10]:
                    print(f"      - {chore.description} | due_date={chore.due_date} | status={chore.status} | assignee_id={chore.assignee_id} | created={chore.created_at}")
            
            # 4. Verificar para cada usuario admin
            admin_users = [u for u in users if crud._is_admin(db, u)]
            
            for admin_user in admin_users:
                print(f"\n   TAREAS PARA ADMIN '{admin_user.name}' (ID={admin_user.id}):")
                
                # Usar la función que usa el endpoint
                tasks_today = crud.get_user_tasks_for_today(db, admin_user.id)
                print(f"   get_user_tasks_for_today() retorna: {len(tasks_today)} tareas")
                
                for task in tasks_today:
                    print(f"      ✅ {task.description} (id={task.id}, due_date={task.due_date}, status={task.status}, assignee_id={task.assignee_id})")
                
                if not tasks_today:
                    print("      ⚠️ NO HAY TAREAS PARA HOY")
                    print(f"      Verificando tareas con due_date == {today_chile}:")
                    chores_with_due_date = db.query(models.Chore).filter(
                        models.Chore.family_id == admin_user.family_id,
                        models.Chore.due_date == today_chile,
                        models.Chore.is_recurrent == False
                    ).all()
                    print(f"      Encontradas en BD: {len(chores_with_due_date)}")
                    for chore in chores_with_due_date:
                        print(f"         - {chore.description} (assignee_id={chore.assignee_id})")
        
        print("\n=== FIN DEL DIAGNÓSTICO ===")
        
    finally:
        db.close()

if __name__ == "__main__":
    diagnose_planning_issue()

