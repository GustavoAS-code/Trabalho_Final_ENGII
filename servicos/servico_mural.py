import os
import uuid
from flask import current_app
from werkzeug.utils import secure_filename
from banco import banco_de_dados as db
from modelos import Campanha, ComprovanteMural, LogAuditoria
from servicos import ErroNegocio


def _extensao_valida(nome_arquivo):
    # Confere se a extensão do arquivo está na lista permitida (PDF, PNG, JPG, JPEG)
    if not nome_arquivo or "." not in nome_arquivo:
        return False
    return nome_arquivo.rsplit(".", 1)[1].lower() in current_app.config["EXTENSOES_PERMITIDAS"]


def publicar_comprovante(campanha_id, titulo_despesa, valor_gasto, descricao, arquivo, gestor_id):
    # Valida campos, sanitiza arquivo, salva em disco e registra log imutável
    if campanha_id is None or isinstance(campanha_id, bool):
        raise ErroNegocio("O campo campanha_id deve ser um numero inteiro valido.", 400)
    try:
        campanha_id_int = int(campanha_id)
    except (TypeError, ValueError):
        raise ErroNegocio("O campo campanha_id deve ser um numero inteiro valido.", 400)

    titulo_limpo = str(titulo_despesa or "").strip()
    if not titulo_limpo:
        raise ErroNegocio("O campo titulo_despesa e obrigatorio.", 400)

    if isinstance(valor_gasto, bool):
        raise ErroNegocio("O campo valor_gasto deve ser numerico.", 400)
    try:
        valor_num = float(valor_gasto)
    except (TypeError, ValueError):
        raise ErroNegocio("O campo valor_gasto deve ser numerico.", 400)
    if valor_num <= 0:
        raise ErroNegocio("O valor gasto deve ser maior que zero.", 422)

    if not arquivo or not arquivo.filename:
        raise ErroNegocio("Envie um arquivo de comprovante (PDF, PNG ou JPG).", 400)

    nome_seguro = secure_filename(arquivo.filename)
    if not _extensao_valida(nome_seguro):
        raise ErroNegocio("Tipo de arquivo nao permitido. Envie apenas PDF, PNG, JPG ou JPEG.", 415)

    # Mede o tamanho em memória antes de gravar para bloquear arquivos acima de 5 MB
    arquivo.seek(0, os.SEEK_END)
    tamanho = arquivo.tell()
    arquivo.seek(0)
    if tamanho == 0:
        raise ErroNegocio("O arquivo enviado esta vazio.", 400)
    if tamanho > current_app.config["TAMANHO_MAXIMO_ARQUIVO_BYTES"]:
        raise ErroNegocio("O arquivo excede o limite de 5 MB.", 413)

    campanha = db.session.get(Campanha, campanha_id_int)
    if not campanha:
        raise ErroNegocio("Campanha nao encontrada.", 404)
    if campanha.equipe.gestor_id != gestor_id:
        raise ErroNegocio("Apenas o gestor da equipe pode publicar no mural.", 403)

    pasta = current_app.config["PASTA_UPLOADS"]
    os.makedirs(pasta, exist_ok=True)
    caminho = os.path.join(pasta, f"{uuid.uuid4().hex}_{nome_seguro}")
    arquivo.save(caminho)
    try:
        comp = ComprovanteMural(
            titulo_despesa=titulo_limpo,
            descricao=str(descricao or "").strip(),
            valor_gasto=round(valor_num, 2),
            nome_arquivo=nome_seguro,
            caminho_arquivo=caminho,
            campanha_id=campanha.id,
        )
        db.session.add(comp)
        db.session.flush()
        db.session.add(
            LogAuditoria(
                acao="COMPROVANTE_PUBLICADO",
                entidade="comprovantes_mural",
                entidade_id=comp.id,
                usuario_id=gestor_id,
                detalhes=f"Comprovante '{comp.titulo_despesa}' na campanha #{campanha.id}.",
            )
        )
        db.session.commit()
        return comp
    # Remove o arquivo salvo se a gravação no banco falhar (consistência)
    except Exception as erro:
        db.session.rollback()
        if os.path.exists(caminho):
            os.remove(caminho)
        raise ErroNegocio(f"Erro ao salvar comprovante: {erro}", 500)


def listar_mural_campanha(campanha_id):
    # Retorna publicamente os comprovantes publicados para a campanha
    campanha = db.session.get(Campanha, int(campanha_id))
    if not campanha:
        raise ErroNegocio("Campanha nao encontrada.", 404)
    return (
        ComprovanteMural.query.filter_by(campanha_id=campanha.id)
        .order_by(ComprovanteMural.id.desc())
        .all()
    )


def listar_auditoria_campanha(campanha_id, gestor_id=None):
    # Lista eventos de auditoria da campanha restringindo o acesso ao gestor dono
    campanha = db.session.get(Campanha, int(campanha_id))
    if not campanha:
        raise ErroNegocio("Campanha nao encontrada.", 404)
    if gestor_id is not None and campanha.equipe.gestor_id != gestor_id:
        raise ErroNegocio("Apenas o gestor da equipe pode consultar a auditoria desta campanha.", 403)
    return (
        LogAuditoria.query.filter(LogAuditoria.detalhes.contains(f"#{campanha.id}."))
        .order_by(LogAuditoria.id.desc())
        .all()
    )
