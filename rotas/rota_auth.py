from flask import Blueprint, jsonify, request
from servicos.servico_auth import autenticar_usuario, cadastrar_usuario

bp_auth = Blueprint("auth", __name__, url_prefix="/auth")


@bp_auth.route("/cadastro", methods=["POST"])
def rota_cadastro():
    dados = request.get_json(silent=True)
    usuario = cadastrar_usuario(dados)
    return jsonify(usuario.para_dicionario()), 201


@bp_auth.route("/login", methods=["POST"])
def rota_login():
    dados = request.get_json(silent=True)
    return jsonify(autenticar_usuario(dados)), 200