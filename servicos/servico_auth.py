from banco import banco_de_dados as db
from modelos import Usuario
from seguranca import gerar_hash_senha, gerar_token_jwt, verificar_senha
from servicos import ErroNegocio

PERFIS_VALIDOS = {"GESTOR", "TORCEDOR"}


def cadastrar_usuario(dados):
    # Valida campos obrigatórios, unicidade de e-mail e persiste novo usuário
    if not isinstance(dados, dict):
        raise ErroNegocio("Corpo da requisicao deve ser um JSON valido.", 400)
    nome = str(dados.get("nome", "")).strip()
    email = str(dados.get("email", "")).strip().lower()
    senha = str(dados.get("senha", "")).strip()
    perfil = str(dados.get("perfil", "TORCEDOR")).strip().upper()
    if not nome or not email or not senha:
        raise ErroNegocio("Os campos nome, email e senha sao obrigatorios.", 400)
    if "@" not in email or "." not in email:
        raise ErroNegocio("Formato de e-mail invalido.", 400)
    if len(senha) < 6:
        raise ErroNegocio("A senha deve ter pelo menos 6 caracteres.", 400)
    if perfil not in PERFIS_VALIDOS:
        raise ErroNegocio("Perfil invalido. Use GESTOR ou TORCEDOR.", 400)
    if Usuario.query.filter_by(email=email).first():
        raise ErroNegocio("Ja existe um usuario cadastrado com este e-mail.", 409)
    # Armazena a senha apenas como hash seguro antes de confirmar no banco
    novo = Usuario(nome=nome, email=email, senha_hash=gerar_hash_senha(senha), perfil=perfil)
    db.session.add(novo)
    db.session.commit()
    return novo


def autenticar_usuario(dados):
    # Confere credenciais de login e devolve token JWT junto aos dados públicos
    if not isinstance(dados, dict):
        raise ErroNegocio("Corpo da requisicao deve ser um JSON valido.", 400)
    email = str(dados.get("email", "")).strip().lower()
    senha = str(dados.get("senha", "")).strip()
    if not email or not senha:
        raise ErroNegocio("Informe email e senha para entrar.", 400)
    usuario = Usuario.query.filter_by(email=email).first()
    if not usuario or not verificar_senha(senha, usuario.senha_hash):
        raise ErroNegocio("E-mail ou senha invalidos.", 401)
    return {"token": gerar_token_jwt(usuario), "usuario": usuario.para_dicionario()}