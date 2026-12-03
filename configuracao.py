import os
from dotenv import load_dotenv

# Carrega as variáveis definidas no arquivo .env para o ambiente
load_dotenv()


def montar_uri_banco():
    # Permite sobrescrever o PostgreSQL via DATABASE_URL
    url_direta = os.getenv("DATABASE_URL")
    if url_direta:
        return url_direta
    usuario = os.getenv("POSTGRES_USER", "esporte_user")
    senha = os.getenv("POSTGRES_PASSWORD", "esporte_pass")
    host = os.getenv("POSTGRES_HOST", "localhost")
    porta = os.getenv("POSTGRES_PORT", "5432")
    banco = os.getenv("POSTGRES_DB", "esporte_db")
    return f"postgresql+psycopg2://{usuario}:{senha}@{host}:{porta}/{banco}"


class Configuracao:
    # Parâmetros de conexão do ORM e regras globais de segurança/upload
    SQLALCHEMY_DATABASE_URI = montar_uri_banco()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CHAVE_SECRETA_JWT = os.getenv("CHAVE_SECRETA_JWT", "chave-secreta-esporte-amador-2026")
    PASTA_UPLOADS = os.getenv("PASTA_UPLOADS", "uploads_mural")
    TAMANHO_MAXIMO_ARQUIVO_BYTES = 5 * 1024 * 1024  # Limite máximo de 5 MB por comprovante
    EXTENSOES_PERMITIDAS = {"pdf", "png", "jpg", "jpeg"}