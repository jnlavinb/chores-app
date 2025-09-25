# backend/app/main.py

import time
import logging
from fastapi import FastAPI, Depends, HTTPException, status, Response, Cookie, Request
from typing import Optional, List
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from jose import jwt, JWTError
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import models, schemas, auth, crud, agent_logic
from .database import SessionLocal
from .logging_config import setup_logging
from . import agent_logic
from .conversation_states import ConversationState


setup_logging()
logger = logging.getLogger(__name__)
app = FastAPI()

# --- Middlewares y Configuración ---
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000
    formatted_process_time = '{0:.2f}'.format(process_time)
    logger.info("Request processed", extra={"method": request.method, "path": request.url.path, "status_code": response.status_code, "process_time_ms": formatted_process_time, "client_host": request.client.host})
    return response

app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# --- Dependencias ---
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(access_token: Optional[str] = Cookie(None), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials", headers={"WWW-Authenticate": "Bearer"})
    if access_token is None: raise credentials_exception
    try:
        payload = jwt.decode(access_token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        email: str = payload.get("sub")
        if email is None: raise credentials_exception
        token_data = schemas.TokenData(email=email)
    except JWTError:
        raise credentials_exception
    user = db.query(models.User).filter(models.User.email == token_data.email).first()
    if user is None: raise credentials_exception
    return user

# --- Endpoints ---

@app.get("/")
def read_root(): return {"Status": "API is running"}

@app.post("/token")
def login_for_access_token(response: Response, db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    user = crud.get_user_by_email(db, email=form_data.username)
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(data={"sub": user.email}, expires_delta=access_token_expires)
    response.set_cookie(key="access_token", value=access_token, httponly=True, samesite='lax', secure=False, path='/', max_age=auth.ACCESS_TOKEN_EXPIRE_MINUTES * 60)
    return {"message": "Login successful"}

@app.post("/users/", response_model=schemas.User)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = crud.create_user(db=db, user=user)
    if db_user is None: raise HTTPException(status_code=400, detail="Email already registered")
    return db_user

@app.get("/users/me/", response_model=schemas.User)
def read_users_me(current_user: models.User = Depends(get_current_user)):
    return current_user

@app.get("/users/me/today-briefing", response_model=List[schemas.Chore])
def get_today_briefing(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return crud.get_chores_for_user_today(db=db, user_id=current_user.id)

@app.get("/chores/", response_model=List[schemas.Chore])
def read_chores_for_family(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return crud.get_chores_by_family(db=db, family_id=current_user.family_id)

@app.post("/chores/", response_model=schemas.Chore)
def create_chore_for_family(chore: schemas.ChoreCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return crud.create_chore(db=db, chore=chore, family_id=current_user.family_id)

@app.patch("/chores/{chore_id}", response_model=schemas.Chore)
def update_chore_endpoint(chore_id: int, chore_update: schemas.ChoreUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    db_chore = crud.get_chore(db, chore_id=chore_id)
    if not db_chore: raise HTTPException(status_code=404, detail="Chore not found")
    if db_chore.family_id != current_user.family_id: raise HTTPException(status_code=403, detail="Not authorized to update this chore")
    return crud.update_chore(db=db, chore_id=chore_id, chore_update=chore_update)


class ChatMessage(BaseModel):
    message: str

@app.post("/chat", response_model=schemas.ChatResponse)
async def chat_with_agent(
    chat_message: ChatMessage,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    message = chat_message.message

    # --- Lógica de Onboarding ---
    # Si la familia no tiene descripción y es el primer mensaje, iniciar onboarding.
    family = crud.get_family(db, family_id=current_user.family_id)
    if not family.description and not message:
        crud.update_user_conversation_state(
            db, 
            current_user.id, 
            state=ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION
        )
        return schemas.ChatResponse(response=f"¡Bienvenido, {current_user.name}! Soy tu asistente personal para el hogar. Para empezar, ¿podrías describirme brevemente tu casa? Por ejemplo: 'Es un departamento de 2 habitaciones y 2 baños con balcón'.")
   
    # `handle_chat_message` ahora puede devolver un diccionario
    agent_response = await agent_logic.handle_chat_message(
        db=db, user=current_user, message=message
    )

        # --- LOG DE DEPURACIÓN ---
    # Imprimimos la respuesta exacta que vamos a enviar.
    print(f"DEBUG: Respuesta a punto de ser enviada: {agent_response}")

    # Construimos el objeto ChatResponse a partir del diccionario
    response_obj = schemas.ChatResponse(**agent_response)
    return response_obj

async def handle_chat(
    request: Request, 
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(get_current_user)
):
    body = await request.json()
    user_message = body.get("message")
    if not user_message:
        raise HTTPException(status_code=400, detail="Message is required")

    response_message = agent_logic.process_chat_message(
        message=user_message, current_user=current_user, db=db
    )
    
    return {"response": response_message}

@app.delete("/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member_from_family_endpoint(
    member_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if not current_user.family_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not part of a family.")
    if current_user.id == member_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot remove yourself.")
    
    user_to_remove = crud.get_user_by_id(db, user_id=member_id)
    
    if not user_to_remove or user_to_remove.family_id != current_user.family_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Member not found in your family.")
    
    crud.remove_user_from_family(db=db, user_id_to_remove=user_to_remove.id, family_id=current_user.family_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@app.post("/logout")
def logout(response: Response):
    response.delete_cookie(key="access_token", samesite='lax', secure=False, path='/')
    return {"message": "Logout successful"}

