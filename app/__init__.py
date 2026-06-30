# app/__init__.py
# Fábrica da aplicação Flask (Application Factory Pattern).
# Criamos o app aqui em vez de no nível global para facilitar testes
# e evitar importações circulares.

from flask import Flask
from .extensions import db
from .error_handlers import register_error_handlers


def create_app():
    """Cria e configura a instância do Flask."""
    app = Flask(__name__, template_folder="templates", static_folder="static")

    # Carrega configurações do objeto Config (lê .env via python-dotenv)
    from .config import Config
    app.config.from_object(Config)

    # Inicializa extensões com o app
    db.init_app(app)

    # Registra handlers de erro centralizados (400, 404, 409, 422, 500)
    register_error_handlers(app)

    # Registra todos os blueprints (rotas da API e das telas web)
    from .routes.produtos import bp as produtos_bp
    from .routes.enderecos import bp as enderecos_bp
    from .routes.contagens import bp as contagens_bp
    from .routes.relatorios import bp as relatorios_bp
    from .routes.views import bp as views_bp

    app.register_blueprint(produtos_bp, url_prefix="/api/produtos")
    app.register_blueprint(enderecos_bp, url_prefix="/api/enderecos")
    app.register_blueprint(contagens_bp, url_prefix="/api/contagens")
    app.register_blueprint(relatorios_bp, url_prefix="/api/relatorios")
    app.register_blueprint(views_bp)  # rotas HTML sem prefixo

    # Cria as tabelas no banco se ainda não existirem
    with app.app_context():
        db.create_all()

    return app
