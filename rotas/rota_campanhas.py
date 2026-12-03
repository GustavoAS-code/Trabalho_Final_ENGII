from flask import Blueprint, g, jsonify, request
from seguranca import exigir_login
from servicos.servico_campanha import (
    buscar_campanha,
    criar_campanha,
    criar_equipe,
    encerrar_campanha,
    listar_campanhas,
    listar_equipes,
)

# Blueprint responsável pelos endpoints de equipes e campanhas
bp_campanhas = Blueprint("campanhas", __name__)


@bp_campanhas.route("/equipes", methods=["POST"])
@exigir_login(perfis_permitidos={"GESTOR"})
def rota_criar_equipe():
    # Permite apenas ao perfil GESTOR cadastrar uma nova equipe amadora
    equipe = criar_equipe(request.get_json(silent=True), gestor_id=g.usuario_id)
    return jsonify(equipe.para_dicionario()), 201


@bp_campanhas.route("/equipes", methods=["GET"])
def rota_listar_equipes():
    # Rota pública para consultar todas as equipes cadastradas
    return jsonify([e.para_dicionario() for e in listar_equipes()]), 200


@bp_campanhas.route("/campanhas", methods=["POST"])
@exigir_login(perfis_permitidos={"GESTOR"})
def rota_criar_campanha():
    # Cria campanha com meta financeira para uma equipe do gestor logado
    campanha = criar_campanha(request.get_json(silent=True), gestor_id=g.usuario_id)
    return jsonify(campanha.para_dicionario()), 201


@bp_campanhas.route("/campanhas", methods=["GET"])
def rota_listar_campanhas():
    # Lista publicamente as campanhas de arrecadação disponíveis
    return jsonify([c.para_dicionario() for c in listar_campanhas()]), 200


@bp_campanhas.route("/campanhas/<int:campanha_id>", methods=["GET"])
def rota_detalhar_campanha(campanha_id):
    # Retorna os detalhes e o saldo atualizado de uma campanha específica
    return jsonify(buscar_campanha(campanha_id).para_dicionario()), 200


@bp_campanhas.route("/campanhas/<int:campanha_id>/encerrar", methods=["PATCH"])
@exigir_login(perfis_permitidos={"GESTOR"})
def rota_encerrar_campanha(campanha_id):
    # Encerra uma campanha ativa pertencente ao gestor autenticado
    campanha = encerrar_campanha(campanha_id, gestor_id=g.usuario_id)
    return jsonify(campanha.para_dicionario()), 200
