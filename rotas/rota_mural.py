from flask import Blueprint, g, jsonify, request
from seguranca import exigir_login
from servicos.servico_mural import (
    listar_auditoria_campanha,
    listar_mural_campanha,
    publicar_comprovante,
)

# Blueprint do Mural de Prestação de Contas e consulta de auditoria
bp_mural = Blueprint("mural", __name__)


@bp_mural.route("/mural/comprovantes", methods=["POST"])
@exigir_login(perfis_permitidos={"GESTOR"})
def rota_publicar_comprovante():
    # Recebe upload multipart/form-data de comprovante e publica no mural
    campanha_id = request.form.get("campanha_id")
    if not campanha_id:
        return jsonify({"erro": "O campo campanha_id e obrigatorio."}), 400
    comp = publicar_comprovante(
        campanha_id=campanha_id,
        titulo_despesa=request.form.get("titulo_despesa", ""),
        valor_gasto=request.form.get("valor_gasto"),
        descricao=request.form.get("descricao", ""),
        arquivo=request.files.get("arquivo"),
        gestor_id=g.usuario_id,
    )
    return jsonify(comp.para_dicionario()), 201


@bp_mural.route("/mural/campanha/<int:campanha_id>", methods=["GET"])
def rota_listar_mural(campanha_id):
    # Endpoint público para consultar comprovantes de uma campanha
    return jsonify([c.para_dicionario() for c in listar_mural_campanha(campanha_id)]), 200


@bp_mural.route("/auditoria/<int:campanha_id>", methods=["GET"])
@exigir_login(perfis_permitidos={"GESTOR"})
def rota_auditoria_campanha(campanha_id):
    # Retorna o log imutável de transações e uploads para o gestor dono
    registros = listar_auditoria_campanha(campanha_id, gestor_id=g.usuario_id)
    return jsonify([r.para_dicionario() for r in registros]), 200
