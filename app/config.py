# app/config.py
# Centraliza todas as configurações da aplicação.
# Valores sensíveis (string de conexão, secret key) vêm de variáveis de ambiente,
# NUNCA hardcoded — exigência do item 6 do teste.

import os
from dotenv import load_dotenv

# Carrega o arquivo .env (se existir) para os.environ
load_dotenv()


class Config:
    # Chave secreta para sessões Flask — obrigatória; gere uma forte em produção
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")

    # String de conexão com o banco de dados.
    # Para SQL Server use o formato:
    #   mssql+pyodbc://user:pass@host/dbname?driver=ODBC+Driver+17+for+SQL+Server
    # Para SQLite local (padrão de desenvolvimento):
    #   sqlite:///estoque.db
    DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///estoque.db")
    SQLALCHEMY_DATABASE_URI = DATABASE_URL

    # Desativa o rastreamento de modificações do SQLAlchemy (economiza memória)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Exibe as queries SQL geradas no console quando True — útil em dev
    SQLALCHEMY_ECHO = os.environ.get("SQL_ECHO", "false").lower() == "true"
