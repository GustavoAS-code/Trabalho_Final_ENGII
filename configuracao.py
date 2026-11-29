import os
from dotenv import load_dotenv

load_dotenv()


def montar_uri_banco():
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
    SQLALCHEMY_DATABASE_URI = montar_uri_banco()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CHAVE_SECRETA_JWT = os.getenv("CHAVE_SECRETA_JWT", "chave-secreta-esporte-amador-2026")
    PASTA_UPLOADS = os.getenv("PASTA_UPLOADS", "uploads_mural")
    TAMANHO_MAXIMO_ARQUIVO_BYTES = 5 * 1024 * 1024
    EXTENSOES_PERMITIDAS = {"pdf", "png", "jpg", "jpeg"}