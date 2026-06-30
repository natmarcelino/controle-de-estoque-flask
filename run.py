# run.py
# Ponto de entrada da aplicação.
# Execute: python run.py   OU   flask run
# Em produção use um servidor WSGI (gunicorn, waitress etc.) apontando para 'run:app'.

from app import create_app

# Cria a instância do app usando a factory
app = create_app()

if __name__ == "__main__":
    # debug=True recarrega o servidor automaticamente ao salvar arquivos
    # NÃO usar debug=True em produção
    app.run(debug=True, host="0.0.0.0", port=5000)
