from banco import banco_de_dados as db
from modelos import Campanha, Doacao, LogAuditoria
from servicos import ErroNegocio

METODOS_VALIDOS = {"PIX", "ASSINATURA"}


def registrar_doacao(dados, torcedor_id):
    # Processa doação simulada validando entrada, idempotência e transação ACID
    if not isinstance(dados, dict):
        raise ErroNegocio("Corpo da requisicao deve ser um JSON valido.", 400)
    campanha_id = dados.get("campanha_id")
    metodo = str(dados.get("metodo") or "PIX").strip().upper()
    chave_bruta = dados.get("chave_idempotencia")
    chave_limpa = str(chave_bruta).strip() if chave_bruta is not None else ""
    chave_limpa = chave_limpa or None

    if campanha_id is None:
        raise ErroNegocio("O campo campanha_id e obrigatorio.", 400)
    if isinstance(campanha_id, bool):
        raise ErroNegocio("O campo campanha_id deve ser um numero inteiro valido.", 400)
    try:
        campanha_id_int = int(campanha_id)
    except (TypeError, ValueError):
        raise ErroNegocio("O campo campanha_id deve ser um numero inteiro valido.", 400)

    valor_bruto = dados.get("valor", 0)
    if isinstance(valor_bruto, bool):
        raise ErroNegocio("O campo valor deve ser numerico.", 400)
    try:
        valor = float(valor_bruto)
    except (TypeError, ValueError):
        raise ErroNegocio("O campo valor deve ser numerico.", 400)
    if valor <= 0:
        raise ErroNegocio("O valor da doacao deve ser maior que zero.", 422)
    if metodo not in METODOS_VALIDOS:
        raise ErroNegocio("Metodo invalido. Use PIX ou ASSINATURA.", 400)

    if chave_limpa:
        # Retorna a doação anterior se a chave de idempotência já foi processada
        existente = Doacao.query.filter_by(chave_idempotencia=chave_limpa).first()
        if existente:
            return existente

    campanha = db.session.get(Campanha, campanha_id_int)
    if not campanha:
        raise ErroNegocio("Campanha nao encontrada.", 404)
    if campanha.status != "ATIVA":
        raise ErroNegocio("Nao e possivel doar para uma campanha encerrada.", 422)

    valor_arredondado = round(valor, 2)
    try:
        # Simulacao ficticia: confirmacao imediata sem gateway financeiro externo
        nova_doacao = Doacao(
            valor=valor_arredondado,
            metodo=metodo,
            status="CONFIRMADA",
            chave_idempotencia=chave_limpa,
            campanha_id=campanha.id,
            torcedor_id=torcedor_id,
        )
        # Atualiza saldo da campanha e grava log na mesma transação atômica
        campanha.valor_arrecadado = round(float(campanha.valor_arrecadado) + valor_arredondado, 2)
        db.session.add(nova_doacao)
        db.session.flush()
        db.session.add(
            LogAuditoria(
                acao="DOACAO_CONFIRMADA",
                entidade="doacoes",
                entidade_id=nova_doacao.id,
                usuario_id=torcedor_id,
                detalhes=f"Doacao simulada R$ {nova_doacao.valor:.2f} na campanha #{campanha.id}.",
            )
        )
        db.session.commit()
        return nova_doacao
    except Exception as erro:
        db.session.rollback()
        raise ErroNegocio(f"Falha ao processar doacao: {erro}", 500)


def listar_doacoes_usuario(torcedor_id):
    # Consulta o histórico de doações realizadas pelo usuário autenticado
    return Doacao.query.filter_by(torcedor_id=torcedor_id).order_by(Doacao.id.desc()).all()
