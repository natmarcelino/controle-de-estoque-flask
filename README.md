# Controle de Estoque por Endereços de Armazém

Aplicação web para controle de inventário físico por endereços (posições) de armazém.

---

## Como instalar e rodar

### Pré-requisitos
- Python 3.10+
- pip

### Passo a passo

```bash
# 1. Clone o repositório
git clone <url-do-repo>
cd estoque

# 2. Crie e ative o ambiente virtual
python -m venv venv
# Linux/macOS:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Configure as variáveis de ambiente
cp .env.example .env
# Edite o .env se quiser trocar o banco ou a secret key

# 5. Popule o banco com dados de exemplo
python seed.py

# 6. Inicie o servidor
python run.py
```

Acesse: **http://localhost:5000**

---

## SQL Server (produção)

No `.env`, altere `DATABASE_URL` para:

```
DATABASE_URL=mssql+pyodbc://usuario:senha@servidor/nome_banco?driver=ODBC+Driver+17+for+SQL+Server
```

Instale também o driver:
```bash
pip install pyodbc
```

---

## Estrutura do projeto

```
estoque/
├── app/
│   ├── __init__.py          # Application factory
│   ├── config.py            # Configurações via variáveis de ambiente
│   ├── extensions.py        # Instância do SQLAlchemy
│   ├── models.py            # Modelos ORM (Produto, Endereco, Contagem)
│   ├── error_handlers.py    # Handlers centralizados de erro HTTP
│   ├── routes/
│   │   ├── produtos.py      # CRUD de produtos (API)
│   │   ├── enderecos.py     # CRUD de endereços (API)
│   │   ├── contagens.py     # Registrar contagem + histórico + importar CSV (API)
│   │   ├── relatorios.py    # Saldo atual + divergência com SQL puro (API)
│   │   └── views.py         # Rotas das telas HTML
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── produtos/lista.html
│   │   ├── enderecos/lista.html
│   │   ├── contagens/registrar.html
│   │   └── relatorios/saldo.html & divergencia.html
│   └── static/
│       ├── css/style.css
│       ├── js/utils.js
│       └── exemplo_contagens.csv
├── seed.py                  # Script de carga de dados
├── run.py                   # Ponto de entrada
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Endpoints da API

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/api/produtos` | Listar produtos (paginação + busca por `?q=`) |
| POST | `/api/produtos` | Criar produto |
| GET | `/api/produtos/:sku` | Buscar produto por SKU |
| PUT | `/api/produtos/:sku` | Atualizar produto |
| DELETE | `/api/produtos/:sku` | Remover produto |
| GET | `/api/enderecos` | Listar endereços |
| POST | `/api/enderecos` | Criar endereço |
| GET | `/api/enderecos/:codigo` | Buscar endereço |
| PUT | `/api/enderecos/:codigo` | Atualizar endereço |
| DELETE | `/api/enderecos/:codigo` | Remover endereço |
| POST | `/api/contagens` | Registrar contagem |
| GET | `/api/contagens/historico/:sku` | Histórico de contagens (filtros opcionais por data) |
| POST | `/api/contagens/importar-csv` | Importar contagens via CSV (bônus) |
| GET | `/api/relatorios/saldo/:codigo` | Saldo atual por endereço |
| GET | `/api/relatorios/divergencia/:codigo` | Relatório de divergência |

---

## SQL puro utilizado

As queries de relatório (`relatorios.py`) são escritas em SQL puro (via `text()` do SQLAlchemy) e estão comentadas linha a linha no código.

**Por que subconsulta correlacionada em vez de `ROW_NUMBER()` / `LAG()`?**

As window functions (`ROW_NUMBER`, `LAG`) exigem SQLite ≥ 3.25 e sintaxe ligeiramente diferente no SQL Server. A abordagem com `MAX(data_hora)` e subconsulta correlacionada funciona em qualquer banco relacional sem ajuste de sintaxe, tornando o código portável para trocar de SQLite para SQL Server sem alterar as queries.

---

## Decisões de arquitetura

- **Application Factory Pattern** — `create_app()` em `app/__init__.py` isola o app das importações globais, facilita testes unitários e evita ciclos de importação.

- **Blueprints por domínio** — cada entidade (produtos, endereços, contagens, relatórios, views) tem seu próprio Blueprint, mantendo o código coeso e evitando um único `routes.py` gigante.

- **Separação API × HTML** — as rotas `/api/*` retornam JSON puro; as rotas `/` retornam HTML. O frontend consome a API via `fetch()`, sem Jinja2 gerando HTML dinâmico para dados — isso simplifica o teste e permite reutilizar a API.

- **Contagem como evento imutável** — nunca atualizamos uma contagem; só inserimos novas. O "saldo atual" é sempre a contagem mais recente. Isso preserva histórico completo e simplifica a auditoria.

- **Tratamento de erros centralizado** — `error_handlers.py` registra handlers para 400/404/409/422/500 que retornam JSON para rotas `/api/*` e texto/HTML para rotas web.

- **SQL Server como banco principal (SQLite como dev)** — a `DATABASE_URL` no `.env` permite trocar sem alterar código.

---

## Trade-offs e o que faria com mais tempo

- **Autenticação** — implementaria Flask-Login com login simples (usuário/senha em banco). Hoje qualquer um pode acessar e modificar dados.
- **Testes automatizados** — escreveria testes com `pytest` e `flask-testing` para cada endpoint, especialmente as validações de negócio.
- **Paginação no frontend** — a tela de relatórios poderia ter ordenação por coluna clicável.
- **Índices compostos no SQL Server** — em produção adicionaria `(produto_id, endereco_id, data_hora DESC)` na tabela `contagens` para acelerar as subconsultas dos relatórios.
- **Docker Compose** — um `docker-compose.yml` tornaria o setup ainda mais simples.

---

## Tempo estimado

~14 horas distribuídas em 3 dias:
- Modelagem e API: ~6h
- Templates HTML + CSS + JS: ~5h
- Seed, CSV, README: ~3h

---

## Diagrama do modelo de dados

```
┌──────────────┐        ┌─────────────────┐        ┌──────────────┐
│   produtos   │        │    contagens    │        │  enderecos   │
├──────────────┤        ├─────────────────┤        ├──────────────┤
│ id (PK)      │◄──────┤ produto_id (FK) │        │ id (PK)      │
│ sku (UNIQUE) │        │ endereco_id (FK)├───────►│ codigo (UNQ) │
│ descricao    │        │ quantidade      │        │ descricao    │
│ unidade      │        │ data_hora (IDX) │        └──────────────┘
└──────────────┘        │ usuario         │
                        └─────────────────┘
```
