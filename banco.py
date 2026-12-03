from flask_sqlalchemy import SQLAlchemy

# Instância global do SQLAlchemy compartilhada entre os módulos
banco_de_dados = SQLAlchemy()


def inicializar_banco(app):
    # Vincula o ORM ao Flask e cria as tabelas automaticamente se não existirem
    banco_de_dados.init_app(app)
    with app.app_context():
        import modelos
        banco_de_dados.create_all()