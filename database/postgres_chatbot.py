import os
from flask import Flask, jsonify
import psycopg2
from psycopg2 import extras 

DB_NAME = os.getenv("DB_NAME", "chatbot")
DB_USER = os.getenv("DB_USER", "chatbot_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "chatbot_user")
DB_HOST = os.getenv("DB_HOST", "localhost") # O nome do serviço Docker Compose
DB_PORT = os.getenv("DB_PORT", "5432")

def get_db_connection():
    """Função para estabelecer a conexão com o banco de dados."""
    conn = None
    try:
        conn = psycopg2.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT
        )
        return conn
    except Exception as e:
        print(f"Erro ao conectar ao banco de dados: {e}")
        return None



if __name__ == '__main__':
   get_db_connection()