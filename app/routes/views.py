# app/routes/views.py
# Rotas que servem as páginas HTML (interface web).
# Cada função renderiza um template Jinja2.
# Os templates fazem chamadas fetch() à API REST — não há lógica de negócio aqui.

from flask import Blueprint, render_template

bp = Blueprint("views", __name__)


@bp.route("/")
def index():
    """Página inicial — redireciona/apresenta o menu principal."""
    return render_template("index.html")


@bp.route("/produtos")
def produtos():
    """Tela de listagem, cadastro e edição de produtos."""
    return render_template("produtos/lista.html")


@bp.route("/enderecos")
def enderecos():
    """Tela de listagem, cadastro e edição de endereços."""
    return render_template("enderecos/lista.html")


@bp.route("/contagens")
def contagens():
    """Formulário para registrar uma nova contagem."""
    return render_template("contagens/registrar.html")


@bp.route("/saldo")
def saldo():
    """Tela de saldo atual por endereço."""
    return render_template("relatorios/saldo.html")


@bp.route("/divergencia")
def divergencia():
    """Tela do relatório de divergência entre contagens."""
    return render_template("relatorios/divergencia.html")
