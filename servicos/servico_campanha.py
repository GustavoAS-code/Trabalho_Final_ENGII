from banco import banco_de_dados as db
from modelos import Campanha, Equipe
from servicos import ErroNegocio


def criar_equipe(dados, gestor_id):
    # Valida os dados da equipe amadora e a vincula ao gestor autenticado
    if not isinstance(dados, dict):
        raise ErroNegocio("Corpo da requisicao deve ser um JSON valido.", 400)
    nome = str(dados.get("nome") or "").strip()
    modalidade = str(dados.get("modalidade") or "").strip()
    cidade = str(dados.get("cidade") or "").strip()
    descricao = str(dados.get("descricao") or "").strip()
    if not nome or not modalidade or not cidade:
        raise ErroNegocio("Os campos nome, modalidade e cidade sao obrigatorios.", 400)
    equipe = Equipe(
        nome=nome,
        modalidade=modalidade,
        cidade=cidade,
        descricao=descricao,
        gestor_id=gestor_id,
    )
    db.session.add(equipe)
    db.session.commit()
    return equipe


def listar_equipes():
    # Retorna todas as equipes cadastradas ordenadas por ID
    return Equipe.query.order_by(Equipe.id.asc()).all()


def criar_campanha(dados, gestor_id):
    # Valida meta positiva, verifica posse da equipe e cria nova campanha
    if not isinstance(dados, dict):
        raise ErroNegocio("Corpo da requisicao deve ser um JSON valido.", 400)
    titulo = str(dados.get("titulo") or "").strip()
    descricao = str(dados.get("descricao") or "").strip()
    equipe_id = dados.get("equipe_id")
    if not titulo or equipe_id is None:
        raise ErroNegocio("Os campos titulo e equipe_id sao obrigatorios.", 400)
    if isinstance(equipe_id, bool):
        raise ErroNegocio("O campo equipe_id deve ser um numero inteiro valido.", 400)
    try:
        equipe_id_int = int(equipe_id)
    except (TypeError, ValueError):
        raise ErroNegocio("O campo equipe_id deve ser um numero inteiro valido.", 400)
    meta_bruta = dados.get("meta_valor", 0)
    if isinstance(meta_bruta, bool):
        raise ErroNegocio("O campo meta_valor deve ser numerico.", 400)
    try:
        meta_valor = float(meta_bruta)
    except (TypeError, ValueError):
        raise ErroNegocio("O campo meta_valor deve ser numerico.", 400)
    if meta_valor <= 0:
        raise ErroNegocio("A meta da campanha deve ser maior que zero.", 422)
    equipe = db.session.get(Equipe, equipe_id_int)
    if not equipe:
        raise ErroNegocio("Equipe nao encontrada.", 404)
    if equipe.gestor_id != gestor_id:
        # Impede que um gestor crie campanhas em equipes de terceiros
        raise ErroNegocio("Voce so pode criar campanhas para suas proprias equipes.", 403)
    campanha = Campanha(
        titulo=titulo,
        descricao=descricao,
        meta_valor=round(meta_valor, 2),
        equipe_id=equipe.id,
    )
    db.session.add(campanha)
    db.session.commit()
    return campanha


def listar_campanhas():
    # Lista campanhas da mais recente para a mais antiga
    return Campanha.query.order_by(Campanha.id.desc()).all()


def buscar_campanha(campanha_id):
    # Busca campanha por ID ou lança erro 404 caso não exista
    campanha = db.session.get(Campanha, campanha_id)
    if not campanha:
        raise ErroNegocio("Campanha nao encontrada.", 404)
    return campanha


def encerrar_campanha(campanha_id, gestor_id):
    # Realiza inativação lógica da campanha validando se o usuário é o dono
    campanha = buscar_campanha(campanha_id)
    if campanha.equipe.gestor_id != gestor_id:
        raise ErroNegocio("Apenas o gestor da equipe pode encerrar esta campanha.", 403)
    campanha.status = "ENCERRADA"
    db.session.commit()
    return campanha
