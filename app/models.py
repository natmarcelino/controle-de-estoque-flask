# app/models.py
# Define o schema do banco de dados usando SQLAlchemy ORM.
# Três entidades principais: Produto, Endereco e Contagem.

from datetime import datetime, timezone
from .extensions import db


class Produto(db.Model):
    """
    Representa um produto no estoque.
    SKU é único e serve como identificador de negócio (além do id interno).
    """
    __tablename__ = "produtos"

    id = db.Column(db.Integer, primary_key=True)

    # SKU: código único do produto (ex: "PROD-001")
    sku = db.Column(db.String(50), unique=True, nullable=False, index=True)

    # Descrição legível (ex: "Parafuso M8 Inox")
    descricao = db.Column(db.String(200), nullable=False)

    # Unidade de medida: UN, CX, PALETE, KG etc.
    unidade = db.Column(db.String(20), nullable=False)

    # Relacionamento: um produto pode ter muitas contagens
    contagens = db.relationship("Contagem", backref="produto", lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        """Serializa para dicionário — usado nas respostas JSON da API."""
        return {
            "id": self.id,
            "sku": self.sku,
            "descricao": self.descricao,
            "unidade": self.unidade,
        }

    def __repr__(self):
        return f"<Produto {self.sku}>"


class Endereco(db.Model):
    """
    Representa um endereço físico no armazém.
    Código segue o padrão R01-P03-N02-A05 (rua-posição-nível-andar).
    """
    __tablename__ = "enderecos"

    id = db.Column(db.Integer, primary_key=True)

    # Código único do endereço (ex: "R01-P03-N02-A05")
    codigo = db.Column(db.String(50), unique=True, nullable=False, index=True)

    # Descrição opcional (ex: "Corredor principal - nível 2")
    descricao = db.Column(db.String(200), nullable=True)

    # Relacionamento: um endereço pode ter muitas contagens
    contagens = db.relationship("Contagem", backref="endereco", lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "codigo": self.codigo,
            "descricao": self.descricao,
        }

    def __repr__(self):
        return f"<Endereco {self.codigo}>"


class Contagem(db.Model):
    """
    Registra a quantidade de um produto encontrada em um endereço
    num determinado momento. É o evento central do domínio.
    Nunca atualizamos uma contagem — só inserimos novas.
    O 'saldo atual' é sempre a contagem mais recente por produto+endereço.
    """
    __tablename__ = "contagens"

    id = db.Column(db.Integer, primary_key=True)

    # Chaves estrangeiras ligando ao produto e ao endereço
    produto_id = db.Column(db.Integer, db.ForeignKey("produtos.id"), nullable=False, index=True)
    endereco_id = db.Column(db.Integer, db.ForeignKey("enderecos.id"), nullable=False, index=True)

    # Quantidade contada — regra: >= 0
    quantidade = db.Column(db.Integer, nullable=False)

    # Data/hora em UTC (ISO 8601) — gerada automaticamente se não informada
    data_hora = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,  # índice para ordenação e filtro por data nos relatórios
    )

    # Quem realizou a contagem (nome livre, sem autenticação obrigatória)
    usuario = db.Column(db.String(100), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "produto_id": self.produto_id,
            "produto_sku": self.produto.sku if self.produto else None,
            "produto_descricao": self.produto.descricao if self.produto else None,
            "endereco_id": self.endereco_id,
            "endereco_codigo": self.endereco.codigo if self.endereco else None,
            "quantidade": self.quantidade,
            # Converte para string ISO 8601 com sufixo Z (UTC)
            "data_hora": self.data_hora.strftime("%Y-%m-%dT%H:%M:%SZ") if self.data_hora else None,
            "usuario": self.usuario,
        }

    def __repr__(self):
        return f"<Contagem produto={self.produto_id} end={self.endereco_id} qty={self.quantidade}>"
