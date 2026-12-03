"""Interface simples de terminal (CLI) para demonstrar a API ao vivo sem alterar o back-end."""

import json
import os
import urllib.error
import urllib.request
import uuid

URL_BASE = os.getenv("API_URL", "http://127.0.0.1:5000")
TOKEN_ATUAL = None
USUARIO_ATUAL = None


def requisitar_json(metodo, rota, dados=None, usar_token=False):
    # Envia requisição HTTP JSON usando biblioteca padrão do Python (sem novas dependências)
    url = f"{URL_BASE}{rota}"
    cabecalhos = {"Content-Type": "application/json"}
    if usar_token and TOKEN_ATUAL:
        cabecalhos["Authorization"] = f"Bearer {TOKEN_ATUAL}"

    corpo = json.dumps(dados).encode("utf-8") if dados is not None else None
    req = urllib.request.Request(url, data=corpo, headers=cabecalhos, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        texto = err.read().decode("utf-8")
        try:
            return err.code, json.loads(texto)
        except ValueError:
            return err.code, {"erro": texto}
    except Exception as err:
        return 0, {"erro": f"Falha ao conectar na API ({URL_BASE}): {err}"}


def enviar_arquivo_mural(campanha_id, titulo, valor, descricao, caminho_arquivo):
    # Monta requisição multipart/form-data para enviar comprovante ao Mural
    if not os.path.exists(caminho_arquivo):
        return 0, {"erro": "Arquivo não encontrado no caminho informado."}

    limite = f"----LimiteCLI{uuid.uuid4().hex}"
    partes = []
    campos = {
        "campanha_id": str(campanha_id),
        "titulo_despesa": titulo,
        "valor_gasto": str(valor),
        "descricao": descricao,
    }
    for chave, val in campos.items():
        partes.append(f"--{limite}\r\nContent-Disposition: form-data; name=\"{chave}\"\r\n\r\n{val}\r\n".encode("utf-8"))

    nome_arq = os.path.basename(caminho_arquivo)
    with open(caminho_arquivo, "rb") as f:
        conteudo = f.read()

    partes.append(
        f"--{limite}\r\nContent-Disposition: form-data; name=\"arquivo\"; filename=\"{nome_arq}\"\r\n"
        f"Content-Type: application/octet-stream\r\n\r\n".encode("utf-8") + conteudo + f"\r\n--{limite}--\r\n".encode("utf-8")
    )
    corpo = b"".join(partes)
    cabecalhos = {
        "Content-Type": f"multipart/form-data; boundary={limite}",
        "Authorization": f"Bearer {TOKEN_ATUAL or ''}",
    }
    req = urllib.request.Request(f"{URL_BASE}/mural/comprovantes", data=corpo, headers=cabecalhos, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))
    except Exception as err:
        return 0, {"erro": str(err)}


def mostrar_resposta(status, dados):
    # Exibe o código HTTP e o JSON formatado no terminal
    print(f"\n[HTTP {status}]")
    print(json.dumps(dados, indent=2, ensure_ascii=False))


def menu():
    global TOKEN_ATUAL, USUARIO_ATUAL
    while True:
        sessao = f"{USUARIO_ATUAL['nome']} ({USUARIO_ATUAL['perfil']})" if USUARIO_ATUAL else "Não autenticado"
        print("\n" + "=" * 55)
        print(" ARRECADAÇÃO NO ESPORTE AMADOR - MENU TERMINAL")
        print(f" Usuário atual: {sessao}")
        print("=" * 55)
        print(" 1. Verificar saúde da API (/health)")
        print(" 2. Cadastrar usuário (GESTOR ou TORCEDOR)")
        print(" 3. Fazer login (JWT)")
        print(" 4. Criar equipe amadora (GESTOR)")
        print(" 5. Criar campanha de arrecadação (GESTOR)")
        print(" 6. Listar campanhas e saldos")
        print(" 7. Simular doação para campanha")
        print(" 8. Publicar comprovante no Mural (GESTOR)")
        print(" 9. Consultar Mural de Prestação de Contas")
        print("10. Consultar Auditoria da campanha (GESTOR)")
        print(" 0. Sair")

        opcao = input("\nEscolha uma opção: ").strip()

        if opcao == "1":
            st, res = requisitar_json("GET", "/health")
            mostrar_resposta(st, res)

        elif opcao == "2":
            nome = input("Nome: ")
            email = input("E-mail: ")
            senha = input("Senha (mín. 6 chars): ")
            perfil = input("Perfil (GESTOR/TORCEDOR): ").strip().upper() or "TORCEDOR"
            st, res = requisitar_json("POST", "/auth/cadastro", {"nome": nome, "email": email, "senha": senha, "perfil": perfil})
            mostrar_resposta(st, res)

        elif opcao == "3":
            email = input("E-mail: ")
            senha = input("Senha: ")
            st, res = requisitar_json("POST", "/auth/login", {"email": email, "senha": senha})
            if st == 200:
                TOKEN_ATUAL = res["token"]
                USUARIO_ATUAL = res["usuario"]
                print("\nLogin realizado! Token JWT salvo na sessão.")
            mostrar_resposta(st, res)

        elif opcao == "4":
            nome = input("Nome da equipe: ")
            mod = input("Modalidade (ex: Futebol): ")
            cid = input("Cidade: ")
            desc = input("Descrição: ")
            st, res = requisitar_json("POST", "/equipes", {"nome": nome, "modalidade": mod, "cidade": cid, "descricao": desc}, usar_token=True)
            mostrar_resposta(st, res)

        elif opcao == "5":
            eq_id = input("ID da equipe: ")
            titulo = input("Título da campanha: ")
            meta = input("Meta em R$: ")
            desc = input("Descrição: ")
            st, res = requisitar_json("POST", "/campanhas", {"equipe_id": int(eq_id), "titulo": titulo, "meta_valor": float(meta), "descricao": desc}, usar_token=True)
            mostrar_resposta(st, res)

        elif opcao == "6":
            st, res = requisitar_json("GET", "/campanhas")
            mostrar_resposta(st, res)

        elif opcao == "7":
            camp_id = input("ID da campanha: ")
            valor = input("Valor da doação (R$): ")
            metodo = input("Método (PIX/ASSINATURA): ").strip().upper() or "PIX"
            chave = input("Chave de idempotência (Enter para gerar): ").strip() or f"cli-{uuid.uuid4().hex[:8]}"
            st, res = requisitar_json("POST", "/doacoes", {"campanha_id": int(camp_id), "valor": float(valor), "metodo": metodo, "chave_idempotencia": chave}, usar_token=True)
            mostrar_resposta(st, res)

        elif opcao == "8":
            camp_id = input("ID da campanha: ")
            titulo = input("Título da despesa: ")
            valor = input("Valor gasto (R$): ")
            desc = input("Descrição: ")
            arq = input("Caminho do arquivo (PDF/PNG/JPG): ").strip().strip('"')
            st, res = enviar_arquivo_mural(camp_id, titulo, valor, desc, arq)
            mostrar_resposta(st, res)

        elif opcao == "9":
            camp_id = input("ID da campanha: ")
            st, res = requisitar_json("GET", f"/mural/campanha/{camp_id}")
            mostrar_resposta(st, res)

        elif opcao == "10":
            camp_id = input("ID da campanha: ")
            st, res = requisitar_json("GET", f"/auditoria/{camp_id}", usar_token=True)
            mostrar_resposta(st, res)

        elif opcao == "0":
            print("Saindo...")
            break
        else:
            print("Opção inválida.")


if __name__ == "__main__":
    menu()
