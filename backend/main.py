from fastapi import FastAPI
from . import models
from .database import engine

# Esta línea crea las tablas definidas en models.py en la base de datos
models.Base.metadata.create_all(bind=engine)

app = FastAPI()

@app.get("/")
def read_root():
    return {"Status": "API is running"}