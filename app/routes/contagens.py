# app/routes/contagens.py
# Endpoints para registrar contagens e consultar histórico por produto.

from datetime import datetime, timezone
from flask import Blueprint, jsonify, request, abort
from ..extensions import db
from ..models import Contagem, Produto, Endereco

bp = Blueprint("contagens", __name__)


@bp.route("", methods=["POST"])
def registrar():
    """
    Registra uma nova contagem.
    Body JSON:
      {
        "sku":          "PROD-001",      (obrigatório)
        "endereco":     "R01-P01-N01-A01", (obrigatório)
        "quantidade":   10,              (obrigatório, >= 0)
        "usuario":      "joao.silva",    (obrigatório)
        "data_hora":    "2024-01-15T10:00:00Z" (opcional, default = agora)
      }
    Retorna 404 se produto ou endereço não existirem.
    Retorna 422 se quantidade for negativa.
    """
    data = request.get_json(silent=True)
    if not data:
        abort(400, description="Body JSON ausente ou inválido.")

    # Valida campos obrigatórios
    erros = []
    for campo in ("sku", "endereco", "usuario"):
        if not data.get(campo, "").strip():
            erros.append(f"Campo '{campo}' é obrigatório.")
    if "quantidade" not in data:
        erros.append("Campo 'quantidade' é obrigatório.")
    if erros:
        abort(422, description=" | ".join(erros))

    # Valida quantidade não-negativa
    try:
        quantidade = int(data["quantidade"])
    except (TypeError, ValueError):
        abort(422, description="Campo 'quantidade' deve ser um número inteiro.")
    if quantidade < 0:
        abort(422, description="Quantidade não pode ser negativa.")

    # Verifica existência do produto
    sku = data["sku"].strip().upper()
    produto = Produto.query.filter_by(sku=sku).first()
    if not produto:
        abort(404, description=f"Produto com SKU '{sku}' não encontrado.")

    # Verifica existência do endereço
    cod_end = data["endereco"].strip().upper()
    endereco = Endereco.query.filter_by(codigo=cod_end).first()
    if not endereco:
        abort(404, description=f"Endereço '{cod_end}' não encontrado.")

    # Data/hora: usa a fornecida ou o momento atual em UTC
    data_hora = datetime.now(timezone.utc)
    if data.get("data_hora"):
        try:
            # Aceita formato ISO 8601 com ou sem Z
            dh_str = data["data_hora"].replace("Z", "+00:00")
            data_hora = datetime.fromisoformat(dh_str)
        except ValueError:
            abort(422, description="data_hora deve estar no formato ISO 8601 (ex: 2024-01-15T10:00:00Z).")

    contagem = Contagem(
        produto_id=produto.id,
        endereco_id=endereco.id,
        quantidade=quantidade,
        usuario=data["usuario"].strip(),
        data_hora=data_hora,
    )
    db.session.add(contagem)
    db.session.commit()

    return jsonify(contagem.to_dict()), 201


@bp.route("/historico/<string:sku>", methods=["GET"])
def historico(sku):
    """
    Retorna histórico de contagens de um produto, ordenado por data.
    Query params opcionais:
      - data_inicio: ISO 8601 (ex: 2024-01-01)
      - data_fim:    ISO 8601 (ex: 2024-12-31)
    """
    produto = Produto.query.filter_by(sku=sku.upper()).first()
    if not produto:
        abort(404, description=f"Produto com SKU '{sku}' não encontrado.")

    query = Contagem.query.filter_by(produto_id=produto.id)

    # Aplica filtros de data se fornecidos
    data_inicio = request.args.get("data_inicio")
    data_fim = request.args.get("data_fim")

    if data_inicio:
        try:
            dt_inicio = datetime.fromisoformat(data_inicio.replace("Z", "+00:00"))
            query = query.filter(Contagem.data_hora >= dt_inicio)
        except ValueError:
            abort(422, description="data_inicio inválida. Use formato ISO 8601.")

    if data_fim:
        try:
            dt_fim = datetime.fromisoformat(data_fim.replace("Z", "+00:00"))
            query = query.filter(Contagem.data_hora <= dt_fim)
        except ValueError:
            abort(422, description="data_fim inválida. Use formato ISO 8601.")

    contagens = query.order_by(Contagem.data_hora.asc()).all()

    return jsonify({
        "produto": produto.to_dict(),
        "total": len(contagens),
        "contagens": [c.to_dict() for c in contagens],
    })


@bp.route("/importar-csv", methods=["POST"])
def importar_csv():
    """
    BÔNUS: Importa contagens a partir de um arquivo CSV.
    Formato esperado do CSV:
      sku,endereco,quantidade,usuario,data_hora
    Linhas com erros são ignoradas e reportadas no retorno.
    """
    import csv, io

    if "arquivo" not in request.files:
        abort(400, description="Envie um arquivo com o campo 'arquivo'.")

    arquivo = request.files["arquivo"]
    conteudo = arquivo.read().decode("utf-8")

    # Detecta o separador automaticamente: ; (Excel pt-BR) ou , (padrão internacional)
    amostra = conteudo[:1024]
    try:
        dialeto = csv.Sniffer().sniff(amostra, delimiters=";,")
        separador = dialeto.delimiter
    except csv.Error:
        separador = ","  # fallback

    reader = csv.DictReader(io.StringIO(conteudo), delimiter=separador)

    importados = 0
    erros = []

    for i, linha in enumerate(reader, start=2):  # linha 1 é o cabeçalho
        try:
            sku = linha.get("sku", "").strip().upper()
            cod_end = linha.get("endereco", "").strip().upper()
            usuario = linha.get("usuario", "").strip()
            quantidade = int(linha.get("quantidade", -1))

            if not all([sku, cod_end, usuario]) or quantidade < 0:
                raise ValueError("Campos obrigatórios ausentes ou inválidos.")

            produto = Produto.query.filter_by(sku=sku).first()
            if not produto:
                raise ValueError(f"Produto '{sku}' não encontrado.")

            endereco = Endereco.query.filter_by(codigo=cod_end).first()
            if not endereco:
                raise ValueError(f"Endereço '{cod_end}' não encontrado.")

            data_hora = datetime.now(timezone.utc)
            dh_raw = linha.get("data_hora", "").strip()
            if dh_raw:
                data_hora = datetime.fromisoformat(dh_raw.replace("Z", "+00:00"))

            db.session.add(Contagem(
                produto_id=produto.id,
                endereco_id=endereco.id,
                quantidade=quantidade,
                usuario=usuario,
                data_hora=data_hora,
            ))
            importados += 1

        except Exception as e:
            erros.append({"linha": i, "erro": str(e)})

    db.session.commit()

    return jsonify({
        "importados": importados,
        "erros": erros,
    }), 200 if not erros else 207  # 207 Multi-Status se houve erros parciais
