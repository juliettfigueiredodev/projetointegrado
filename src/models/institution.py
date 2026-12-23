from src.validators import CNPJValidator, EmailValidator, PhoneValidator
from .user import User


class Institution(User):
    def __init__(self, cnpj, institution_name, user_id, user_type, email, password, endereco, telefone):
        super().__init__(user_id, user_type, email, password, endereco, telefone)
        # chama método de validação de Email
        EmailValidator(email)
        # chama método de validação de CNPJ
        CNPJValidator(cnpj)
        # chama método de validação de Telefone
        PhoneValidator(telefone)
        self.cnpj = cnpj
        self.institution_name = institution_name

