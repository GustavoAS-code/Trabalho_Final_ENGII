from flask_sqlalchemy import SQLAlchemy

banco_de_dados = SQLAlchemy()


def inicializar_banco(app):
    banco_de_dados.init_app(app)
    with app.app_context():
        import modelos
        banco_de_dados.create_all()