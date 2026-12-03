import io
import pytest
from app import criar_app


@pytest.fixture
def cliente(tmp_path):
    # Cria cliente de testes isolado com banco SQLite e pasta de uploads temporária
    app = criar_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'teste.db'}",
        "PASTA_UPLOADS": str(tmp_path / "uploads"),
    })
    with app.test_client() as client:
        yield client


def _cadastrar_e_logar(cliente, nome, email, senha, perfil):
    # Helper que cadastra um usuário e retorna seu token JWT para os testes
    r1 = cliente.post("/auth/cadastro", json={"nome": nome, "email": email, "senha": senha, "perfil": perfil})
    assert r1.status_code == 201
    r2 = cliente.post("/auth/login", json={"email": email, "senha": senha})
    assert r2.status_code == 200
    return r2.get_json()["token"]


def test_saude_da_api(cliente):
    # CT-01: verifica se a rota /health responde HTTP 200 com banco conectado
    r = cliente.get("/health")
    assert r.status_code == 200 and r.get_json()["status"] == "ok"


def test_cadastro_duplicado_e_login_invalido(cliente):
    # CT-02: valida bloqueio de e-mail repetido (409) e senha errada (401)
    _cadastrar_e_logar(cliente, "Pedro", "pedro@esporte.br", "123456", "GESTOR")
    r_dup = cliente.post("/auth/cadastro", json={"nome": "Outro", "email": "pedro@esporte.br", "senha": "123456", "perfil": "TORCEDOR"})
    assert r_dup.status_code == 409
    r_err = cliente.post("/auth/login", json={"email": "pedro@esporte.br", "senha": "errada"})
    assert r_err.status_code == 401


def test_criacao_equipe_e_campanha_com_autorizacao(cliente):
    # CT-03: garante que TORCEDOR recebe 403 e apenas GESTOR cria equipe/campanha
    tg = _cadastrar_e_logar(cliente, "Gestor", "g@clube.br", "123456", "GESTOR")
    tt = _cadastrar_e_logar(cliente, "Torcedor", "t@clube.br", "123456", "TORCEDOR")
    r_403 = cliente.post("/equipes", json={"nome": "Varzea FC", "modalidade": "Futebol", "cidade": "Picos"}, headers={"Authorization": f"Bearer {tt}"})
    assert r_403.status_code == 403
    eq = cliente.post("/equipes", json={"nome": "Varzea FC", "modalidade": "Futebol", "cidade": "Picos"}, headers={"Authorization": f"Bearer {tg}"}).get_json()
    camp = cliente.post("/campanhas", json={"titulo": "Uniformes", "meta_valor": 1000, "equipe_id": eq["id"]}, headers={"Authorization": f"Bearer {tg}"})
    assert camp.status_code == 201


def test_doacao_simulada_e_idempotencia(cliente):
    # CT-04: valida bloqueio de valor negativo (422) e idempotência sem duplicar saldo
    tg = _cadastrar_e_logar(cliente, "Gestor", "g2@clube.br", "123456", "GESTOR")
    tt = _cadastrar_e_logar(cliente, "Apoiador", "a2@clube.br", "123456", "TORCEDOR")
    eq = cliente.post("/equipes", json={"nome": "Uniao", "modalidade": "Futsal", "cidade": "Picos"}, headers={"Authorization": f"Bearer {tg}"}).get_json()
    camp = cliente.post("/campanhas", json={"titulo": "Bolas", "meta_valor": 500, "equipe_id": eq["id"]}, headers={"Authorization": f"Bearer {tg}"}).get_json()
    assert cliente.post("/doacoes", json={"campanha_id": camp["id"], "valor": -10}, headers={"Authorization": f"Bearer {tt}"}).status_code == 422
    payload = {"campanha_id": camp["id"], "valor": 150, "metodo": "PIX", "chave_idempotencia": "pix-001"}
    r1 = cliente.post("/doacoes", json=payload, headers={"Authorization": f"Bearer {tt}"})
    r2 = cliente.post("/doacoes", json=payload, headers={"Authorization": f"Bearer {tt}"})
    assert r1.status_code == 201 and r1.get_json()["id"] == r2.get_json()["id"]
    assert cliente.get(f"/campanhas/{camp['id']}").get_json()["valor_arrecadado"] == 150.0


def test_mural_upload_seguro_e_auditoria(cliente):
    # CT-05: valida rejeição de .exe (415), upload de .pdf (201) e geração de log
    tg = _cadastrar_e_logar(cliente, "Gestor", "gm@clube.br", "123456", "GESTOR")
    eq = cliente.post("/equipes", json={"nome": "Atletico", "modalidade": "Futebol", "cidade": "Picos"}, headers={"Authorization": f"Bearer {tg}"}).get_json()
    camp = cliente.post("/campanhas", json={"titulo": "Campo", "meta_valor": 2000, "equipe_id": eq["id"]}, headers={"Authorization": f"Bearer {tg}"}).get_json()
    r_exe = cliente.post("/mural/comprovantes", data={"campanha_id": str(camp["id"]), "titulo_despesa": "X", "valor_gasto": "10", "arquivo": (io.BytesIO(b"x"), "virus.exe")}, content_type="multipart/form-data", headers={"Authorization": f"Bearer {tg}"})
    assert r_exe.status_code == 415
    r_pdf = cliente.post("/mural/comprovantes", data={"campanha_id": str(camp["id"]), "titulo_despesa": "Redes", "valor_gasto": "320", "arquivo": (io.BytesIO(b"%PDF"), "nota.pdf")}, content_type="multipart/form-data", headers={"Authorization": f"Bearer {tg}"})
    assert r_pdf.status_code == 201
    assert len(cliente.get(f"/auditoria/{camp['id']}", headers={"Authorization": f"Bearer {tg}"}).get_json()) == 1