import os
from flask import Flask, jsonify
from sqlalchemy import text
from banco import banco_de_dados as db, inicializar_banco
from configuracao import Configuracao
from rotas.rota_auth import bp_auth
from rotas.rota_campanhas import bp_campanhas
from rotas.rota_doacoes import bp_doacoes
from rotas.rota_mural import bp_mural
from servicos import ErroNegocio


def criar_app(config_personalizada=None):
    # Fábrica da aplicação Flask: configura banco, registra módulos e erros globais
    app = Flask(__name__)
    app.config.from_object(Configuracao)
    if config_personalizada:
        app.config.update(config_personalizada)
    app.json.ensure_ascii = False
    inicializar_banco(app)

    # Registra os Blueprints de cada módulo de domínio (Monólito Modular)
    app.register_blueprint(bp_auth)
    app.register_blueprint(bp_campanhas)
    app.register_blueprint(bp_doacoes)
    app.register_blueprint(bp_mural)

    @app.route("/health", methods=["GET"])
    def verificar_saude():
        # Testa conectividade real com o banco para monitoramento da API
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify({"status": "ok", "banco": "conectado"}), 200
        except Exception as erro:
            return jsonify({"status": "erro", "detalhes": str(erro)}), 503

    @app.errorhandler(ErroNegocio)
    def tratar_erro_negocio(erro):
        # Converte erros de regra de negócio em resposta JSON padronizada
        return jsonify({"erro": erro.mensagem}), erro.status_http

    @app.errorhandler(404)
    def tratar_nao_encontrado(_erro):
        # Padroniza resposta JSON para rotas ou recursos inexistentes
        return jsonify({"erro": "Recurso nao encontrado na API."}), 404

    @app.errorhandler(405)
    def tratar_metodo_nao_permitido(_erro):
        # Padroniza resposta JSON quando o verbo HTTP não é suportado na rota
        return jsonify({"erro": "Metodo HTTP nao permitido para esta rota."}), 405

    @app.errorhandler(Exception)
    def tratar_erro_interno(erro):
        # Garante rollback preventivo no banco caso ocorra falha inesperada (HTTP 500)
        db.session.rollback()
        return jsonify({"erro": f"Erro interno do servidor: {erro}"}), 500

    return app


if __name__ == "__main__":
    aplicacao = criar_app()
    aplicacao.run(
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", "5000")),
        debug=True,
    )
