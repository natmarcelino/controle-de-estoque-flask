# app/routes/enderecos.py
# CRUD completo de endereços de armazém via REST/JSON.
# Estrutura idêntica ao de produtos — mantém consistência no código.

from flask import Blueprint, jsonify, request, abort
from ..extensions import db
from ..models import Endereco

bp = Blueprint("enderecos", __name__)


@bp.route("", methods=["GET"])
def listar():
    """
    Lista endereços com paginação e busca opcional por código ou descrição.
    Query params: page, per_page, q
    """
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 100)
    q = request.args.get("q", "").strip()

    query = Endereco.query

    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(Endereco.codigo.ilike(like), Endereco.descricao.ilike(like))
        )

    paginado = query.order_by(Endereco.codigo).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "items": [e.to_dict() for e in paginado.items],
        "total": paginado.total,
        "page": paginado.page,
        "pages": paginado.pages,
        "per_page": paginado.per_page,
    })


@bp.route("/<string:codigo>", methods=["GET"])
def buscar(codigo):
    """Busca endereço pelo código único."""
    endereco = Endereco.query.filter_by(codigo=codigo.upper()).first()
    if not endereco:
        abort(404, description=f"Endereço com código '{codigo}' não encontrado.")
    return jsonify(endereco.to_dict())


@bp.route("", methods=["POST"])
def criar():
    """
    Cria novo endereço.
    Body JSON: { "codigo": "R01-P01-N01-A01", "descricao": "..." }
    descricao é opcional.
    """
    data = request.get_json(silent=True)
    if not data:
        abort(400, description="Body JSON ausente ou inválido.")

    codigo = data.get("codigo", "").strip().upper()
    if not codigo:
        abort(422, description="Campo 'codigo' é obrigatório.")

    if Endereco.query.filter_by(codigo=codigo).first():
        abort(409, description=f"Já existe um endereço com código '{codigo}'.")

    endereco = Endereco(
        codigo=codigo,
        descricao=data.get("descricao", "").strip() or None,
    )
    db.session.add(endereco)
    db.session.commit()

    return jsonify(endereco.to_dict()), 201


@bp.route("/<string:codigo>", methods=["PUT"])
def atualizar(codigo):
    """Atualiza a descrição de um endereço. Código não muda."""
    endereco = Endereco.query.filter_by(codigo=codigo.upper()).first()
    if not endereco:
        abort(404, description=f"Endereço '{codigo}' não encontrado.")

    data = request.get_json(silent=True)
    if not data:
        abort(400, description="Body JSON ausente ou inválido.")

    if "descricao" in data:
        endereco.descricao = data["descricao"].strip() or None

    db.session.commit()
    return jsonify(endereco.to_dict())


@bp.route("/<string:codigo>", methods=["DELETE"])
def remover(codigo):
    """Remove endereço e todas as contagens associadas (cascade)."""
    endereco = Endereco.query.filter_by(codigo=codigo.upper()).first()
    if not endereco:
        abort(404, description=f"Endereço '{codigo}' não encontrado.")

    db.session.delete(endereco)
    db.session.commit()
    return "", 204
