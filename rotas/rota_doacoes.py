from flask import Blueprint, g, jsonify, request
from seguranca import exigir_login
from servicos.servico_doacao import listar_doacoes_usuario, registrar_doacao

# Blueprint de doações agrupando as rotas sob o prefixo /doacoes
bp_doacoes = Blueprint("doacoes", __name__, url_prefix="/doacoes")


@bp_doacoes.route("", methods=["POST"])
@exigir_login()
def rota_registrar_doacao():
    # Registra doação simulada para usuário autenticado e atualiza saldo
    doacao = registrar_doacao(request.get_json(silent=True), torcedor_id=g.usuario_id)
    return jsonify(doacao.para_dicionario()), 201


@bp_doacoes.route("/minhas", methods=["GET"])
@exigir_login()
def rota_minhas_doacoes():
    # Lista o histórico de contribuições do usuário logado
    return jsonify([d.para_dicionario() for d in listar_doacoes_usuario(g.usuario_id)]), 200
