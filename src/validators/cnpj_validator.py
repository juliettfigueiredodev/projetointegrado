import re


class CNPJValidator:
    PADRAO = re.compile(r"^\d{14}$")

    def __init__(self, cnpj: str) -> None:
        if self.valida_cnpj(cnpj):
            self.cnpj = self._limpar_cnpj(cnpj)
        else:
            raise ValueError("CNPJ inválido")

    def _limpar_cnpj(self, cnpj: str) -> str:
        # Remove pontos, barras e hífens do CNPJ
        return re.sub(r"[^0-9]", "", cnpj)

    def valida_cnpj(self, cnpj: str) -> bool:
        if not isinstance(cnpj, str):
            return False

        cnpj_limpo = self._limpar_cnpj(cnpj)

        if not self.PADRAO.fullmatch(cnpj_limpo):
            return False

        # Rejeita CNPJs com todos os dígitos iguais (ex: 00000000000000)
        if cnpj_limpo == cnpj_limpo[0] * 14:
            return False

        # Cálculo do primeiro dígito verificador
        peso1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        soma1 = sum(int(cnpj_limpo[i]) * peso1[i] for i in range(12))
        resto1 = soma1 % 11
        digito1 = "0" if resto1 < 2 else str(11 - resto1)

        # Cálculo do segundo dígito verificador
        peso2 = [6] + peso1
        soma2 = sum(int(cnpj_limpo[i]) * peso2[i] for i in range(13))
        resto2 = soma2 % 11
        digito2 = "0" if resto2 < 2 else str(11 - resto2)

        return cnpj_limpo[-2:] == digito1 + digito2
