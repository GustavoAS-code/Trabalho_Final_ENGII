from datetime import datetime, timezone
from banco import banco_de_dados as db


def agora_utc():
    # Retorna data e hora atuais em UTC para padronizar registros no banco
    return datetime.now(timezone.utc)


class Usuario(db.Model):
    # Tabela de usuários com distinção de perfil (GESTOR ou TORCEDOR)
    __tablename__ = "usuarios"
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    senha_hash = db.Column(db.String(255), nullable=False)
    perfil = db.Column(db.String(20), nullable=False, default="TORCEDOR")
    criado_em = db.Column(db.DateTime, nullable=False, default=agora_utc)
    equipes = db.relationship("Equipe", back_populates="gestor", lazy=True)
    doacoes = db.relationship("Doacao", back_populates="torcedor", lazy=True)

    def para_dicionario(self):
        # Serializa os dados públicos do usuário omitindo o hash da senha
        return {
            "id": self.id,
            "nome": self.nome,
            "email": self.email,
            "perfil": self.perfil,
            "criado_em": self.criado_em.isoformat(),
        }
    
class Equipe(db.Model):
    # Tabela de equipes esportivas amadoras vinculadas a um gestor (FK)
    __tablename__ = "equipes"
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    modalidade = db.Column(db.String(60), nullable=False)
    cidade = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.Text, nullable=False, default="")
    gestor_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    criado_em = db.Column(db.DateTime, nullable=False, default=agora_utc)
    gestor = db.relationship("Usuario", back_populates="equipes")
    campanhas = db.relationship("Campanha", back_populates="equipe", cascade="all, delete-orphan")

    def para_dicionario(self):
        # Serializa os dados da equipe para retorno JSON na API
        return {
            "id": self.id,
            "nome": self.nome,
            "modalidade": self.modalidade,
            "cidade": self.cidade,
            "descricao": self.descricao,
            "gestor_id": self.gestor_id,
        }

class Campanha(db.Model):
    # Tabela de campanhas com meta financeira e saldo acumulado (1:N com Equipe)
    __tablename__ = "campanhas"
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(150), nullable=False)
    descricao = db.Column(db.Text, nullable=False, default="")
    meta_valor = db.Column(db.Float, nullable=False)
    valor_arrecadado = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(20), nullable=False, default="ATIVA")
    equipe_id = db.Column(db.Integer, db.ForeignKey("equipes.id", ondelete="CASCADE"), nullable=False)
    criado_em = db.Column(db.DateTime, nullable=False, default=agora_utc)
    equipe = db.relationship("Equipe", back_populates="campanhas")
    doacoes = db.relationship("Doacao", back_populates="campanha", cascade="all, delete-orphan")
    comprovantes = db.relationship("ComprovanteMural", back_populates="campanha", cascade="all, delete-orphan")

    def para_dicionario(self):
        # Calcula o percentual atingido da meta e serializa a campanha
        progresso = round((self.valor_arrecadado / self.meta_valor) * 100, 2) if self.meta_valor > 0 else 0.0
        return {
            "id": self.id,
            "titulo": self.titulo,
            "descricao": self.descricao,
            "meta_valor": round(float(self.meta_valor), 2),
            "valor_arrecadado": round(float(self.valor_arrecadado), 2),
            "progresso_percentual": progresso,
            "status": self.status,
            "equipe_id": self.equipe_id,
            "equipe_nome": self.equipe.nome if self.equipe else None,
        }


class Doacao(db.Model):
    # Tabela de doações simuladas com chave única de idempotência
    __tablename__ = "doacoes"
    id = db.Column(db.Integer, primary_key=True)
    valor = db.Column(db.Float, nullable=False)
    metodo = db.Column(db.String(30), nullable=False, default="PIX")
    status = db.Column(db.String(20), nullable=False, default="CONFIRMADA")
    chave_idempotencia = db.Column(db.String(100), unique=True, nullable=True)
    campanha_id = db.Column(db.Integer, db.ForeignKey("campanhas.id", ondelete="CASCADE"), nullable=False)
    torcedor_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    criado_em = db.Column(db.DateTime, nullable=False, default=agora_utc)
    campanha = db.relationship("Campanha", back_populates="doacoes")
    torcedor = db.relationship("Usuario", back_populates="doacoes")

    def para_dicionario(self):
        # Serializa os dados da transação de doação
        return {
            "id": self.id,
            "valor": round(float(self.valor), 2),
            "metodo": self.metodo,
            "status": self.status,
            "chave_idempotencia": self.chave_idempotencia,
            "campanha_id": self.campanha_id,
            "torcedor_id": self.torcedor_id,
            "criado_em": self.criado_em.isoformat(),
        }


class ComprovanteMural(db.Model):
    # Tabela de comprovantes e notas fiscais do Mural de Prestação de Contas
    __tablename__ = "comprovantes_mural"
    id = db.Column(db.Integer, primary_key=True)
    titulo_despesa = db.Column(db.String(150), nullable=False)
    descricao = db.Column(db.Text, nullable=False, default="")
    valor_gasto = db.Column(db.Float, nullable=False)
    nome_arquivo = db.Column(db.String(200), nullable=False)
    caminho_arquivo = db.Column(db.String(255), nullable=False)
    campanha_id = db.Column(db.Integer, db.ForeignKey("campanhas.id", ondelete="CASCADE"), nullable=False)
    enviado_em = db.Column(db.DateTime, nullable=False, default=agora_utc)
    campanha = db.relationship("Campanha", back_populates="comprovantes")

    def para_dicionario(self):
        # Serializa o comprovante sem expor o caminho físico interno no servidor
        return {
            "id": self.id,
            "titulo_despesa": self.titulo_despesa,
            "descricao": self.descricao,
            "valor_gasto": round(float(self.valor_gasto), 2),
            "nome_arquivo": self.nome_arquivo,
            "campanha_id": self.campanha_id,
            "enviado_em": self.enviado_em.isoformat(),
        }


class LogAuditoria(db.Model):
    # Tabela append-only (imutável) para rastrear doações e publicações no mural
    __tablename__ = "logs_auditoria"
    id = db.Column(db.Integer, primary_key=True)
    acao = db.Column(db.String(60), nullable=False)
    entidade = db.Column(db.String(50), nullable=False)
    entidade_id = db.Column(db.Integer, nullable=False)
    usuario_id = db.Column(db.Integer, nullable=False)
    detalhes = db.Column(db.Text, nullable=False, default="")
    registrado_em = db.Column(db.DateTime, nullable=False, default=agora_utc)

    def para_dicionario(self):
        # Serializa o evento de auditoria com data/hora em formato ISO
        return {
            "id": self.id,
            "acao": self.acao,
            "entidade": self.entidade,
            "entidade_id": self.entidade_id,
            "usuario_id": self.usuario_id,
            "detalhes": self.detalhes,
            "registrado_em": self.registrado_em.isoformat(),
        }