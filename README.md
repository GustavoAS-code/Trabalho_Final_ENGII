# Arrecadação no Esporte Amador — Back-end (ES II - UFPI)

Back-end da plataforma SaaS **Arrecadação no Esporte Amador** (Engenharia de Software II - UFPI/CSHNB).

## Integrantes
- Pedro Luiz de Moura Marques
- Gustavo Antonio de Sousa
- Rian de Oliveira Leal

## Arquitetura
- **Estilo:** Cliente-Servidor com Monólito Modular em Camadas e API RESTful.
- **Camadas:** `rotas/` (HTTP) -> `servicos/` (Regras de negócio) -> `modelos.py` e `banco.py` (PostgreSQL/SQLAlchemy).

## Como Executar
1. Copie `.env.example` para `.env` e suba o PostgreSQL: `docker compose up -d`
2. Crie a venv e instale as dependências: `python -m venv venv`, ative e rode `pip install -r requirements.txt`
3. Inicie a API: `python app.py` (teste em `GET http://127.0.0.1:5000/health`)
4. Rode os testes automatizados: `pytest -v`