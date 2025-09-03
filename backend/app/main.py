# backend/app/main.py

import time
import logging
import re
import datetime
from fastapi import FastAPI, Depends, HTTPException, status, Response, Cookie, Request 
from typing import Optional
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from sqlalchemy.orm import Session
from datetime import timedelta
from jose import jwt, JWTError
from typing import List

# Import the CORS middleware
from fastapi.middleware.cors import CORSMiddleware

from . import models, schemas, auth, crud, chat_logic
from .database import SessionLocal, engine
from .logging_config import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

app = FastAPI()

# --- Middleware for Request Logging ---
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    
    response = await call_next(request)
    
    process_time = (time.time() - start_time) * 1000
    formatted_process_time = '{0:.2f}'.format(process_time)
    
    logger.info(
        "Request processed",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "process_time_ms": formatted_process_time,
            "client_host": request.client.host,
        }
    )
    
    return response

# --- CORS Configuration ---
origins = [
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Dependencies ---

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token", auto_error=False)

def get_current_user(access_token: Optional[str] = Cookie(None), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if access_token is None:
        raise credentials_exception
    
    try:
        # THE FIX: Use the access_token from the cookie directly. No "Bearer" prefix or splitting needed.
        token = access_token
        payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = schemas.TokenData(email=email)
    except JWTError: # We no longer need to catch IndexError
        raise credentials_exception
    
    user = db.query(models.User).filter(models.User.email == token_data.email).first()
    if user is None:
        raise credentials_exception
    return user

# --- Endpoints ---

@app.get("/")
def read_root():
    return {"Status": "API is running"}

@app.post("/chat", response_model=schemas.ChatResponse)
def handle_chat_message(
    message: schemas.ChatMessage,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Procesa un mensaje del usuario, maneja la lógica conversacional y devuelve una respuesta.
    """
    user_input = message.text.lower()
    state = message.conversation_state
    context = message.context or {}

    # --- Lógica de conversación por estado ---
    if state == 'awaiting_email':
        member_name = context.get("pendingMemberName", "La persona")
        crud.create_family_member(db, schemas.MemberCreate(name=member_name, email=message.text), family_id=current_user.family_id)
        return schemas.ChatResponse(text=f"¡Hecho! Le he enviado una invitación a {member_name}.")

    if state == 'awaiting_postpone_confirm':
        chore_id = context.get("choreIdToPostpone")
        if chore_id and any(w in user_input for w in ['sí', 'si', 'dale', 'ok']):
            tomorrow = datetime.date.today() + datetime.timedelta(days=1)
            crud.update_chore(db, chore_id, schemas.ChoreUpdate(due_date=tomorrow))
            return schemas.ChatResponse(text="Ok, la he movido para mañana.")
        else:
            return schemas.ChatResponse(text="Entendido, la dejaré como estaba por ahora.")

    # --- Detección de intenciones ---
    
    # Intención: Añadir Tarea (REGEX CORREGIDO Y MEJORADO)
    add_chore_match = re.match(r"(?:añade|agrega|crea)(?:\s+la\s+tarea(?:\s+de)?)?\s+(.*)", user_input)
    if add_chore_match:
        description = add_chore_match.group(1).strip()
        if description:
            crud.create_chore(db, schemas.ChoreCreate(description=description), family_id=current_user.family_id)
            return schemas.ChatResponse(text=f"Ok, he añadido '{description}' a la lista de tareas.")

    # Intención: Consultar estado
    query_keywords = ["qué queda", "que queda", "qué falta", "que falta", "tareas pendientes", "que tareas"]
    if any(keyword in user_input for keyword in query_keywords):
        all_chores = crud.get_chores_by_family(db, family_id=current_user.family_id)
        pending_chores = [chore for chore in all_chores if chore.status == 'pending']
        if not pending_chores:
            return schemas.ChatResponse(text="¡Buenas noticias! No hay ninguna tarea pendiente en este momento.")
        else:
            tasks_list_str = "\n".join([f"- {chore.description}" for chore in pending_chores])
            return schemas.ChatResponse(text=f"Claro, estas son las tareas pendientes:\n{tasks_list_str}")

    # Intención: Completar tarea
    completion_keywords = ["listo", "terminé", "ya", "hecho", "completado"]
    if any(keyword in user_input for keyword in completion_keywords):
        all_chores = crud.get_chores_by_family(db, family_id=current_user.family_id)
        pending_chores = [chore for chore in all_chores if chore.status == 'pending']
        input_words = set(user_input.split())
        best_match = None
        highest_score = 0
        for chore in pending_chores:
            chore_words = set(chore.description.lower().split())
            score = len(input_words.intersection(chore_words))
            if score > highest_score:
                highest_score = score
                best_match = chore
        if best_match and highest_score > 0:
            crud.update_chore_status(db, chore_id=best_match.id, status="completed")
            return schemas.ChatResponse(text=f"¡Genial! Ya he marcado '{best_match.description}' como completada.")
        else:
            return schemas.ChatResponse(text="¡Fantástico! Si te referías a una tarea específica, no la encontré, pero confío en ti.")
            
    # Intención: Invitar miembro
    invite_match = re.match(r"(invita a|añade a)\s*(\w+)", user_input)
    if invite_match:
        name = invite_match.group(2).strip()
        return schemas.ChatResponse(text=f"Claro, ¿cuál es el email de {name}?", next_state='awaiting_email', context={"pendingMemberName": name})
        
    # Intención: Posponer tarea
    postpone_keywords = ["no puedo", "posponer", "aplazar"]
    if any(keyword in user_input for keyword in postpone_keywords):
        all_chores = crud.get_chores_by_family(db, family_id=current_user.family_id)
        pending_chores = [chore for chore in all_chores if chore.status == 'pending']
        input_words = set(user_input.split())
        best_match = None
        highest_score = 0
        for chore in pending_chores:
            chore_words = set(chore.description.lower().split())
            score = len(input_words.intersection(chore_words))
            if score > highest_score:
                highest_score = score
                best_match = chore
        if best_match:
            return schemas.ChatResponse(text=f"¡No hay problema! ¿Muevo '{best_match.description}' para mañana?", next_state='awaiting_postpone_confirm', context={"choreIdToPostpone": best_match.id})

    # Respuesta por defecto
    return schemas.ChatResponse(text="No estoy seguro de cómo ayudarte con eso todavía.")

@app.get("/families/{family_id}", response_model=schemas.Family)
def read_family(family_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # Security check: Ensure the user belongs to the family they are trying to access
    if current_user.family_id != family_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this family")
    
    db_family = crud.get_family(db, family_id=family_id)
    if db_family is None:
        raise HTTPException(status_code=404, detail="Family not found")
    return db_family

@app.put("/families/{family_id}", response_model=schemas.Family)
def update_family_details(
    family_id: int, 
    family: schemas.FamilyUpdate, 
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(get_current_user)
):
    # Ensure the user is updating their own family's details
    if current_user.family_id != family_id:
        raise HTTPException(status_code=403, detail="Not authorized to update this family")
    
    db_family = crud.update_family(db=db, family_id=family_id, family=family)
    if db_family is None:
        raise HTTPException(status_code=404, detail="Family not found")
        
    return db_family

@app.post("/families/{family_id}/members", response_model=List[schemas.User])
def add_family_members(
    family_id: int,
    members: List[schemas.MemberCreate],
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if current_user.family_id != family_id:
        raise HTTPException(status_code=403, detail="Not authorized to add members to this family")

    created_users = []
    for member in members:
        created_user = crud.create_family_member(db=db, member=member, family_id=family_id)
        # THE FIX: Only append the user if they were successfully created
        if created_user:
            created_users.append(created_user)
    return created_users

@app.post("/token")
def login_for_access_token(response: Response, db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    user = crud.get_user_by_email(db, email=form_data.username)
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    
    response.set_cookie(
        key="access_token", 
        value=access_token, 
        httponly=True,
        samesite='lax',
        secure=False,
        path='/',
        max_age=auth.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )
    return {"message": "Login successful"}



@app.post("/users/", response_model=schemas.User)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = crud.create_user(db=db, user=user)
    if db_user is None:
        raise HTTPException(status_code=400, detail="Email already registered")
    return db_user

@app.get("/users/me/", response_model=schemas.User)
def read_users_me(current_user: models.User = Depends(get_current_user)):
    return current_user

@app.patch("/chores/{chore_id}", response_model=schemas.Chore)
def update_chore_endpoint(
    chore_id: int,
    chore_update: schemas.ChoreUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Updates the properties of a chore (e.g., status, due_date).
    """
    db_chore = crud.get_chore(db, chore_id=chore_id)
    if not db_chore:
        raise HTTPException(status_code=404, detail="Chore not found")

    # Security check
    if db_chore.family_id != current_user.family_id:
        raise HTTPException(status_code=403, detail="Not authorized to update this chore")

    return crud.update_chore(db=db, chore_id=chore_id, chore_update=chore_update)

@app.get("/chores/", response_model=List[schemas.Chore])
def read_chores_for_family(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Gets all chores for the current user's family.
    """
    return crud.get_chores_by_family(db=db, family_id=current_user.family_id)

@app.post("/chores/", response_model=schemas.Chore)
def create_chore_for_family(
    chore: schemas.ChoreCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Creates a new chore for the current user's family.
    """
    return crud.create_chore(db=db, chore=chore, family_id=current_user.family_id)


@app.get("/users/me/today-briefing", response_model=List[schemas.Chore])
def get_today_briefing(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Gets the list of chores due today for the current user.
    """
    return crud.get_chores_for_user_today(db=db, user_id=current_user.id)

@app.get("/chat/init", response_model=schemas.ChatInitResponse)
def get_chat_initialization(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Determina el mensaje inicial para el chat.
    Inicia el flujo de onboarding si es necesario.
    """
    initial_message = chat_logic.get_initial_message(db=db, current_user=current_user)
    return schemas.ChatInitResponse(initial_message=initial_message)

@app.post("/chat", response_model=schemas.ChatResponse)
def handle_chat(
    chat_request: schemas.ChatRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Endpoint central para procesar todos los mensajes conversacionales.
    """
    # Llama a la lógica centralizada para obtener la respuesta
    reply_text = chat_logic.process_message(
        message=chat_request.message,
        current_user=current_user,
        db=db
    )
    return schemas.ChatResponse(reply=reply_text)

@app.post("/logout")
def logout(response: Response):
    response.delete_cookie(
        key="access_token", 
        samesite='lax', 
        secure=False, 
        path='/'
    )
    return {"message": "Logout successful"}