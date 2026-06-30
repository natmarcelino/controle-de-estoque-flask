# app/routes/produtos.py
# CRUD completo de produtos via REST/JSON.
# Cada função corresponde a um endpoint da API.

from flask import Blueprint, jsonify, request, abort
from ..extensions import db
from ..models import Produto

# Blueprint agrupa as rotas de produto; o prefixo /api/produtos é definido em __init__.py
bp = Blueprint("produtos", __name__)


@bp.route("", methods=["GET"])
def listar():
    """
    Lista todos os produtos com paginação.
    Query params:
      - page  (int, default 1)
      - per_page (int, default 20, max 100)
      - q (str) — filtra por SKU ou descrição (busca parcial, case-insensitive)
    """
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 100)
    q = request.args.get("q", "").strip()

    query = Produto.query

    # Filtro de busca opcional — LIKE nos dois campos
    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(Produto.sku.ilike(like), Produto.descricao.ilike(like))
        )

    # paginate() retorna um objeto com items, total, pages etc.
    paginado = query.order_by(Produto.sku).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "items": [p.to_dict() for p in paginado.items],
        "total": paginado.total,
        "page": paginado.page,
        "pages": paginado.pages,
        "per_page": paginado.per_page,
    })


@bp.route("/<string:sku>", methods=["GET"])
def buscar(sku):
    """Busca um produto pelo SKU. Retorna 404 se não encontrar."""
    produto = Produto.query.filter_by(sku=sku.upper()).first()
    if not produto:
        abort(404, description=f"Produto com SKU '{sku}' não encontrado.")
    return jsonify(produto.to_dict())


@bp.route("", methods=["POST"])
def criar():
    """
    Cria um novo produto.
    Body JSON: { "sku": "...", "descricao": "...", "unidade": "..." }
    Retorna 409 se SKU já existir.
    """
    data = request.get_json(silent=True)
    if not data:
        abort(400, description="Body JSON ausente ou inválido.")

    # Validação dos campos obrigatórios
    erros = []
    for campo in ("sku", "descricao", "unidade"):
        if not data.get(campo, "").strip():
            erros.append(f"Campo '{campo}' é obrigatório.")
    if erros:
        abort(422, description=" | ".join(erros))

    sku = data["sku"].strip().upper()

    # Verifica unicidade do SKU (409 Conflict)
    if Produto.query.filter_by(sku=sku).first():
        abort(409, description=f"Já existe um produto com SKU '{sku}'.")

    produto = Produto(
        sku=sku,
        descricao=data["descricao"].strip(),
        unidade=data["unidade"].strip().upper(),
    )
    db.session.add(produto)
    db.session.commit()

    # 201 Created com o recurso criado no body
    return jsonify(produto.to_dict()), 201


@bp.route("/<string:sku>", methods=["PUT"])
def atualizar(sku):
    """
    Atualiza descrição e/ou unidade de um produto.
    SKU não pode ser alterado (é o identificador).
    """
    produto = Produto.query.filter_by(sku=sku.upper()).first()
    if not produto:
        abort(404, description=f"Produto com SKU '{sku}' não encontrado.")

    data = request.get_json(silent=True)
    if not data:
        abort(400, description="Body JSON ausente ou inválido.")

    # Só atualiza os campos fornecidos (PATCH-like dentro de PUT)
    if "descricao" in data:
        produto.descricao = data["descricao"].strip()
    if "unidade" in data:
        produto.unidade = data["unidade"].strip().upper()

    db.session.commit()
    return jsonify(produto.to_dict())


@bp.route("/<string:sku>", methods=["DELETE"])
def remover(sku):
    """
    Remove um produto pelo SKU.
    Graças ao cascade='all, delete-orphan' no model,
    as contagens associadas são removidas automaticamente.
    """
    produto = Produto.query.filter_by(sku=sku.upper()).first()
    if not produto:
        abort(404, description=f"Produto com SKU '{sku}' não encontrado.")

    db.session.delete(produto)
    db.session.commit()

    # 204 No Content — sucesso sem body
    return "", 204
