from dotenv import load_dotenv 
from flask_jwt_extended import JWTManager
import os
import logging
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

BLOCKLIST = set()
jwt = JWTManager()
db = SQLAlchemy()
migrate = Migrate()

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
             # Se a chave não for encontrada (nem no env do sistema, nem no .env), levanta um erro
             raise ValueError("A chave da API da OpenAI (OPENAI_API_KEY) não está configurada.")

