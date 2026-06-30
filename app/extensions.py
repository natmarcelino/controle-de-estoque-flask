# app/extensions.py
# Instâncias de extensões criadas fora do app para evitar importações circulares.
# O db é inicializado depois em create_app() via db.init_app(app).

from flask_sqlalchemy import SQLAlchemy

# Única instância do SQLAlchemy compartilhada por toda a aplicação
db = SQLAlchemy()
