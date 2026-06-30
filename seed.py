#!/usr/bin/env python3
# seed.py
# Popula o banco com dados de exemplo de uma distribuidora de bebidas (estilo Ambev).

from datetime import datetime, timedelta, timezone
from app import create_app
from app.extensions import db
from app.models import Produto, Endereco, Contagem

PRODUTOS = [
    {"sku": "SKOL-LT-350",   "descricao": "Skol Lata 350ml",                  "unidade": "CX"},
    {"sku": "BRAH-LT-350",   "descricao": "Brahma Lata 350ml",                 "unidade": "CX"},
    {"sku": "ANT-LT-350",    "descricao": "Antarctica Lata 350ml",             "unidade": "CX"},
    {"sku": "CORONA-LN-330", "descricao": "Corona Long Neck 330ml",            "unidade": "CX"},
    {"sku": "BECA-LT-269",   "descricao": "Beats Limão Lata 269ml",            "unidade": "CX"},
    {"sku": "GUAT-LT-473",   "descricao": "Guaraná Antarctica Lata 473ml",     "unidade": "CX"},
    {"sku": "AGUA-500",      "descricao": "Água Mineral Crystal 500ml",        "unidade": "PALETE"},
    {"sku": "SKOL-KG-5L",    "descricao": "Skol Chopp Barril 5L",              "unidade": "UN"},
    {"sku": "BRAH-ZERO-350", "descricao": "Brahma Zero Álcool Lata 350ml",     "unidade": "CX"},
    {"sku": "LIMON-LT-310",  "descricao": "Limonada Beats Seltzer Lata 310ml", "unidade": "CX"},
]

ENDERECOS = [
    {"codigo": "C01-P01-N01-A01", "descricao": "Câmara Fria 1 — Cervejas Lata"},
    {"codigo": "C01-P02-N01-A01", "descricao": "Câmara Fria 1 — Long Neck"},
    {"codigo": "C02-P01-N01-A01", "descricao": "Câmara Fria 2 — Não Alcoólicos"},
    {"codigo": "EXP-P01-N01-A01", "descricao": "Área de Expedição — Saída"},
    {"codigo": "EST-P01-N01-A01", "descricao": "Estoque Seco — Barris e Paletes"},
]


def seed():
    app = create_app()

    with app.app_context():
        print("🗑  Limpando dados existentes...")
        Contagem.query.delete()
        Produto.query.delete()
        Endereco.query.delete()
        db.session.commit()

        print("🍺  Inserindo produtos...")
        produtos_obj = []
        for p in PRODUTOS:
            obj = Produto(**p)
            db.session.add(obj)
            produtos_obj.append(obj)
        db.session.commit()

        print("📍  Inserindo endereços...")
        enderecos_obj = []
        for e in ENDERECOS:
            obj = Endereco(**e)
            db.session.add(obj)
            enderecos_obj.append(obj)
        db.session.commit()

        print("🔢  Inserindo contagens...")
        agora = datetime.now(timezone.utc)
        usuarios = ["carlos.almoxarife", "fernanda.estoque", "rodrigo.logistica", "ana.supervisora"]

        contagens_criadas = 0
        for i, produto in enumerate(produtos_obj):
            for j, endereco in enumerate(enderecos_obj[:2]):
                for k in range(3):
                    delta_dias = 30 - (k * 10) - (j * 2) - i
                    data_hora = agora - timedelta(days=delta_dias, hours=i, minutes=j * 15)
                    base = (i + 1) * 20
                    variacao = [base, base + 10, base - 5][k % 3]
                    db.session.add(Contagem(
                        produto_id=produto.id,
                        endereco_id=endereco.id,
                        quantidade=max(0, variacao),
                        usuario=usuarios[(i + j + k) % len(usuarios)],
                        data_hora=data_hora,
                    ))
                    contagens_criadas += 1

        db.session.commit()

        print(f"\n✅  Seed concluído!")
        print(f"   Produtos:   {len(produtos_obj)}")
        print(f"   Endereços:  {len(enderecos_obj)}")
        print(f"   Contagens:  {contagens_criadas}")
        print(f"\n   Rode 'flask run' e acesse http://localhost:5000")


if __name__ == "__main__":
    seed()
