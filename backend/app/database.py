import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Lee la URL de la base de datos desde las variables de entorno
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL")

# Crea el "motor" de SQLAlchemy para conectar
engine = create_engine(SQLALCHEMY_DATABASE_URL)

# Crea una clase que generará nuevas sesiones de base de datos
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Una clase base que nuestros modelos de la base de datos heredarán
Base = declarative_base()