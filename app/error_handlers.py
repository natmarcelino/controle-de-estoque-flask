# app/error_handlers.py
# Tratamento centralizado de erros — item 6 do teste.
# Garante que TODOS os erros da API retornem JSON com estrutura consistente.
# Erros das rotas web retornam HTML.

from flask import jsonify, request


def _is_api_request():
    """Verifica se a requisição veio da API (espera JSON) ou da interface web."""
    # Considera API qualquer rota que comece com /api/ ou que peça JSON
    return request.path.startswith("/api/") or request.accept_mimetypes.accept_json


def register_error_handlers(app):
    """Registra handlers para os status HTTP mais comuns."""

    @app.errorhandler(400)
    def bad_request(e):
        if _is_api_request():
            return jsonify({"erro": "Requisição inválida", "detalhe": str(e)}), 400
        return str(e), 400

    @app.errorhandler(404)
    def not_found(e):
        if _is_api_request():
            return jsonify({"erro": "Recurso não encontrado", "detalhe": str(e)}), 404
        return str(e), 404

    @app.errorhandler(409)
    def conflict(e):
        if _is_api_request():
            return jsonify({"erro": "Conflito de dados", "detalhe": str(e)}), 409
        return str(e), 409

    @app.errorhandler(422)
    def unprocessable(e):
        if _is_api_request():
            return jsonify({"erro": "Dados inválidos", "detalhe": str(e)}), 422
        return str(e), 422

    @app.errorhandler(500)
    def internal_error(e):
        if _is_api_request():
            return jsonify({"erro": "Erro interno do servidor", "detalhe": str(e)}), 500
        return str(e), 500
