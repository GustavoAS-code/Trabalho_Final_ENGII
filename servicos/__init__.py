class ErroNegocio(Exception):
    # Exceção de domínio usada pelos serviços para devolver mensagem e status HTTP
    def __init__(self, mensagem, status_http=400):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status_http = status_http