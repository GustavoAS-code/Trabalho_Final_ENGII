from flask import Blueprint, g, jsonify, request
from seguranca import exigir_login
from servicos.servico_doacao import listar_doacoes_usuario, registrar_doacao

bp_doacoes = Blueprint("doacoes", __name__, url_prefix="/doacoes")


@bp_doacoes.route("", methods=["POST"])
@exigir_login()
def rota_registrar_doacao():
    doacao = registrar_doacao(request.get_json(silent=True), torcedor_id=g.usuario_id)
    return jsonify(doacao.para_dicionario()), 201


@bp_doacoes.route("/minhas", methods=["GET"])
@exigir_login()
def rota_minhas_doacoes():
    return jsonify([d.para_dicionario() for d in listar_doacoes_usuario(g.usuario_id)]), 200
