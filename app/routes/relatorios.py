# app/routes/relatorios.py
# Endpoints de relatório: saldo atual por endereço e divergência entre contagens.
# ATENÇÃO: este módulo usa SQL PURO (texto) conforme exigido pelo item 6 do teste.
# As queries estão comentadas linha a linha para facilitar a avaliação.

from flask import Blueprint, jsonify, abort
from sqlalchemy import text
from ..extensions import db
from ..models import Endereco

bp = Blueprint("relatorios", __name__)


@bp.route("/saldo/<string:codigo_endereco>", methods=["GET"])
def saldo_por_endereco(codigo_endereco):
    """
    Retorna a quantidade atual (contagem mais recente) de cada produto
    em um determinado endereço.

    Estratégia SQL: para cada produto que já foi contado neste endereço,
    pegamos apenas a linha com a data_hora máxima (= mais recente).
    Usamos uma subconsulta correlacionada para isso.
    """
    # Verifica existência do endereço antes de executar SQL
    endereco = Endereco.query.filter_by(codigo=codigo_endereco.upper()).first()
    if not endereco:
        abort(404, description=f"Endereço '{codigo_endereco}' não encontrado.")

    # ----------------------------------------------------------------
    # SQL PURO — Saldo atual por endereço
    # Explicação da query:
    #
    #   SELECT
    #     p.sku,                          -- código único do produto
    #     p.descricao,                    -- nome legível
    #     p.unidade,                      -- unidade de medida
    #     c.quantidade,                   -- quantidade da contagem mais recente
    #     c.data_hora,                    -- quando foi contado
    #     c.usuario                       -- quem contou
    #   FROM contagens c
    #   JOIN produtos p ON p.id = c.produto_id
    #   WHERE
    #     c.endereco_id = :endereco_id    -- filtra pelo endereço pedido
    #     AND c.data_hora = (             -- subconsulta: pega o maior data_hora
    #       SELECT MAX(c2.data_hora)
    #       FROM contagens c2
    #       WHERE c2.produto_id = c.produto_id
    #         AND c2.endereco_id = c.endereco_id
    #     )
    #   ORDER BY p.sku
    #
    # Por que subconsulta correlacionada e não ROW_NUMBER()?
    # SQLite não suporta ROW_NUMBER() em versões antigas, e a subconsulta
    # com MAX() funciona em SQLite, SQL Server, PostgreSQL e MySQL.
    # ----------------------------------------------------------------
    sql_saldo = text("""
        SELECT
            p.sku,
            p.descricao,
            p.unidade,
            c.quantidade,
            c.data_hora,
            c.usuario
        FROM contagens c
        JOIN produtos p ON p.id = c.produto_id
        WHERE
            c.endereco_id = :endereco_id
            AND c.data_hora = (
                SELECT MAX(c2.data_hora)
                FROM contagens c2
                WHERE c2.produto_id = c.produto_id
                  AND c2.endereco_id = c.endereco_id
            )
        ORDER BY p.sku
    """)

    resultado = db.session.execute(sql_saldo, {"endereco_id": endereco.id}).fetchall()

    itens = [
        {
            "sku": row.sku,
            "descricao": row.descricao,
            "unidade": row.unidade,
            "quantidade": row.quantidade,
            "ultima_contagem": str(row.data_hora),
            "usuario": row.usuario,
        }
        for row in resultado
    ]

    return jsonify({
        "endereco": endereco.to_dict(),
        "total_produtos": len(itens),
        "saldo": itens,
    })


@bp.route("/divergencia/<string:codigo_endereco>", methods=["GET"])
def divergencia(codigo_endereco):
    """
    Para cada produto no endereço, calcula a diferença entre as duas
    contagens mais recentes (quantidade_atual - quantidade_anterior).

    Classifica como:
      - "aumento"    → diferença positiva
      - "reducao"    → diferença negativa
      - "estavel"    → diferença zero
      - "sem_historico" → produto com apenas uma contagem (sem comparação possível)

    Este é o ponto central de SQL/lógica do teste.
    """
    endereco = Endereco.query.filter_by(codigo=codigo_endereco.upper()).first()
    if not endereco:
        abort(404, description=f"Endereço '{codigo_endereco}' não encontrado.")

    # ----------------------------------------------------------------
    # SQL PURO — Relatório de divergência
    #
    # A estratégia é usar duas subconsultas correlacionadas:
    #   1) c_atual: a contagem mais recente do produto neste endereço
    #   2) c_ant:   a segunda contagem mais recente (a imediatamente anterior)
    #
    # Passo a passo da query principal:
    #
    # 1. Selecionamos produtos distintos que têm pelo menos uma contagem
    #    neste endereço (subconsulta em FROM).
    #
    # 2. Para cada produto encontrado, buscamos:
    #    - a quantidade mais recente  → MAX(data_hora) + inner join
    #    - a quantidade penúltima     → MAX(data_hora) < data_hora_atual
    #
    # 3. Se não há contagem anterior (LEFT JOIN retorna NULL), o produto
    #    é marcado como "sem_historico".
    #
    # 4. A diferença é calculada diretamente no SQL:
    #    (quantidade_atual - quantidade_anterior)
    #
    # Por que não usar LAG()?
    # LAG() é uma window function não disponível em SQLite < 3.25.
    # Esta query com subconsultas correlacionadas funciona em qualquer
    # banco relacional (SQLite, SQL Server, PostgreSQL, MySQL).
    # ----------------------------------------------------------------
    sql_divergencia = text("""
        SELECT
            p.sku,
            p.descricao,
            p.unidade,

            /* Quantidade atual: da contagem mais recente */
            c_atual.quantidade   AS qtd_atual,
            c_atual.data_hora    AS data_atual,
            c_atual.usuario      AS usuario_atual,

            /* Quantidade anterior: da penúltima contagem (pode ser NULL) */
            c_ant.quantidade     AS qtd_anterior,
            c_ant.data_hora      AS data_anterior,

            /* Diferença calculada no banco */
            CASE
                WHEN c_ant.quantidade IS NULL THEN NULL
                ELSE c_atual.quantidade - c_ant.quantidade
            END AS diferenca

        FROM (
            /* Subquery: produtos distintos com contagem neste endereço */
            SELECT DISTINCT produto_id
            FROM contagens
            WHERE endereco_id = :endereco_id
        ) AS produtos_do_endereco

        /* Junta com a tabela de produtos para pegar SKU e descrição */
        JOIN produtos p ON p.id = produtos_do_endereco.produto_id

        /* Junta com a contagem mais recente de cada produto */
        JOIN contagens c_atual
            ON c_atual.produto_id = produtos_do_endereco.produto_id
           AND c_atual.endereco_id = :endereco_id
           AND c_atual.data_hora = (
               /* Maior data_hora = contagem mais recente */
               SELECT MAX(cx.data_hora)
               FROM contagens cx
               WHERE cx.produto_id = produtos_do_endereco.produto_id
                 AND cx.endereco_id = :endereco_id
           )

        /* LEFT JOIN com a penúltima contagem (pode não existir) */
        LEFT JOIN contagens c_ant
            ON c_ant.produto_id = produtos_do_endereco.produto_id
           AND c_ant.endereco_id = :endereco_id
           AND c_ant.data_hora = (
               /* Maior data_hora MENOR QUE a data da contagem atual */
               SELECT MAX(cy.data_hora)
               FROM contagens cy
               WHERE cy.produto_id = produtos_do_endereco.produto_id
                 AND cy.endereco_id = :endereco_id
                 AND cy.data_hora < c_atual.data_hora
           )

        ORDER BY p.sku
    """)

    resultado = db.session.execute(
        sql_divergencia, {"endereco_id": endereco.id}
    ).fetchall()

    itens = []
    for row in resultado:
        # Determina o status baseado na diferença calculada no SQL
        if row.diferenca is None:
            status = "sem_historico"
        elif row.diferenca > 0:
            status = "aumento"
        elif row.diferenca < 0:
            status = "reducao"
        else:
            status = "estavel"

        itens.append({
            "sku": row.sku,
            "descricao": row.descricao,
            "unidade": row.unidade,
            "quantidade_atual": row.qtd_atual,
            "data_atual": str(row.data_atual),
            "usuario_atual": row.usuario_atual,
            "quantidade_anterior": row.qtd_anterior,
            "data_anterior": str(row.data_anterior) if row.data_anterior else None,
            "diferenca": row.diferenca,
            "status": status,
        })

    return jsonify({
        "endereco": endereco.to_dict(),
        "total": len(itens),
        "divergencias": itens,
    })
