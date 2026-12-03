from datetime import datetime, timedelta, timezone
from functools import wraps
import jwt
from flask import current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash


def gerar_hash_senha(senha_plana):
    # Gera hash seguro com salting (PBKDF2) para não salvar senha em texto claro
    return generate_password_hash(senha_plana)


def verificar_senha(senha_plana, senha_hash):
    # Compara a senha digitada com o hash armazenado no banco
    return check_password_hash(senha_hash, senha_plana)


def gerar_token_jwt(usuario):
    # Emite token JWT assinado (HS256) com validade de 12 horas e perfil do usuário
    agora = datetime.now(timezone.utc)
    carga = {
        "sub": str(usuario.id),
        "email": usuario.email,
        "perfil": usuario.perfil,
        "iat": agora,
        "exp": agora + timedelta(hours=12),
    }
    chave = current_app.config["CHAVE_SECRETA_JWT"]
    return jwt.encode(carga, chave, algorithm="HS256")


def exigir_login(perfis_permitidos=None):
    # Decorator que valida o Bearer Token JWT e restringe acesso por perfil (RBAC)
    def decorador(funcao):
        @wraps(funcao)
        def wrapper(*args, **kwargs):
            cabecalho = request.headers.get("Authorization", "")
            if not cabecalho.startswith("Bearer "):
                return jsonify({"erro": "Token de autenticacao nao informado."}), 401
            token = cabecalho.split(" ", 1)[1].strip()
            try:
                chave = current_app.config["CHAVE_SECRETA_JWT"]
                dados = jwt.decode(token, chave, algorithms=["HS256"])
            except jwt.ExpiredSignatureError:
                return jsonify({"erro": "Token expirado. Faca login novamente."}), 401
            except jwt.InvalidTokenError:
                return jsonify({"erro": "Token de autenticacao invalido."}), 401
            # Injeta id e perfil no contexto global da requisição para uso nas rotas
            g.usuario_id = int(dados["sub"])
            g.usuario_perfil = dados["perfil"]
            if perfis_permitidos and g.usuario_perfil not in perfis_permitidos:
                return jsonify({"erro": "Acesso negado para o seu perfil de usuario."}), 403
            return funcao(*args, **kwargs)
        return wrapper
    return decorador