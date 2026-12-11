from flask import Flask, jsonify, request
from flasgger import Swagger, swag_from
from src.services.donation_service import DonationService
from src.models import Donor, Institution
from src.validators import CPFValidator
from src.infrastructure import UserDB

app = Flask(__name__)

swagger_template = {
    "swagger": "2.0",
    "info": {
        "title": "EducaSolidário — API de Gerenciamento de Doações",
        "description": (
            "API RESTful do sistema EducaSolidário voltada ao gerenciamento de "
            "doações de materiais escolares e ao cadastro de usuários "
            "(doadores e instituições de ensino) na região do CRAJUBAR. "
            "Permite registrar intenções de doação, listar com filtros "
            "(status, doador e instituição), consultar detalhes por ID, "
            "atualizar o status (pendente, confirmada, entregue) e cancelar "
            "doações em andamento conforme as regras do DonationService."
        ),
        "version": "1.0.0",
        "termsOfService": "https://educasolidario.org/termos-de-uso",
        "contact": {
            "name": "Equipe EducaSolidário — Projeto Integrado IV (UFCA)",
            "email": "contato@educasolidario.org",
        },
        "license": {
            "name": "Projeto Integrado IV — UFCA",
        },
    },
    "tags": [
        {
            "name": "Doações",
            "description": (
                "Operações de gerenciamento de doações: criação, listagem com "
                "filtros, consulta por ID, evolução de status e cancelamento."
            ),
        },
        {
            "name": "Usuários",
            "description": (
                "Operações de cadastro de usuários (doadores pessoa física com "
                "CPF ou instituições com CNPJ)."
            ),
        },
    ],
}

swagger_config = {
    "headers": [],
    "specs": [
        {
            "endpoint": "apispec_1",
            "route": "/apispec_1.json",
            "rule_filter": lambda rule: True,
            "model_filter": lambda tag: True,
        }
    ],
    "static_url_path": "/flasgger_static",
    "swagger_ui": True,
    "specs_route": "/apidocs/",
}

swagger = Swagger(app, template=swagger_template, config=swagger_config)

donation_service = DonationService()

# 1. Rota para cadastrar um novo usuário (doador ou instituição)

@app.post('/api/usuarios')

@swag_from('docstrings/cadastrar_usuario.yml')

def cadastrar_usuario():
    dados = request.get_json()
    if not dados:
        return jsonify({"mensagem": "Corpo da requisição deve ser um JSON válido."}), 400

    user_type = dados.get("user_type")
    if user_type not in ["donor", "institution"]:
        return jsonify({
            "mensagem": "Campo 'user_type' inválido. Valores aceitos: 'donor' ou 'institution'."
        }), 400

    email = dados.get("email")
    password = dados.get("password")
    endereco = dados.get("endereco")
    telefone = dados.get("telefone")

    if not all([email, password, endereco, telefone]):
        return jsonify({
            "mensagem": "Campos obrigatórios ausentes: 'email', 'password', 'endereco' e 'telefone'."
        }), 400

    try:
        if user_type == "donor":
            cpf = dados.get("cpf")
            name = dados.get("name")
            date_birth = dados.get("date_birth")

            if not all([cpf, name, date_birth]):
                return jsonify({
                    "mensagem": "Para cadastro de doador, os campos 'cpf', 'name' e 'date_birth' são obrigatórios."
                }), 400

            validador_cpf = CPFValidator(str(cpf))
            if not validador_cpf.valida_cpf():
                return jsonify({"mensagem": "CPF informado é inválido."}), 400

            novo_usuario = Donor(
                user_id=1,
                user_type="donor",
                email=str(email),
                password=str(password),
                endereco=str(endereco),
                telefone=str(telefone),
                cpf=str(cpf),
                name=str(name),
                date_birth=str(date_birth),
            )

            response_data = {
                "user_id": novo_usuario.user_id,
                "user_type": novo_usuario.user_type,
                "email": novo_usuario.email,
                "endereco": novo_usuario.endereco,
                "telefone": novo_usuario.telefone,
                "name": novo_usuario.name,
                "cpf": novo_usuario.cpf,
                "date_birth": novo_usuario.date_birth,
            }

        else:  # institution
            cnpj = dados.get("cnpj")
            institution_name = dados.get("institution_name")

            if not all([cnpj, institution_name]):
                return jsonify({
                    "mensagem": "Para cadastro de instituição, os campos 'cnpj' e 'institution_name' são obrigatórios."
                }), 400

            novo_usuario = Institution(
                user_id=2,
                user_type="institution",
                email=str(email),
                password=str(password),
                endereco=str(endereco),
                telefone=str(telefone),
                cnpj=str(cnpj),
                institution_name=str(institution_name),
            )

            response_data = {
                "user_id": novo_usuario.user_id,
                "user_type": novo_usuario.user_type,
                "email": novo_usuario.email,
                "endereco": novo_usuario.endereco,
                "telefone": novo_usuario.telefone,
                "institution_name": novo_usuario.institution_name,
                "cnpj": novo_usuario.cnpj,
            }

        # Tenta persistência se o PostgreSQL estiver ativo
        try:
            db = UserDB()
            db.save(novo_usuario)
        except Exception as db_err:
            print(f"[Aviso DB]: Banco offline ou não configurado: {db_err}")

        return jsonify({
            "mensagem": "Usuário cadastrado com sucesso!",
            "usuario": response_data
        }), 201

    except ValueError as e:
        return jsonify({"mensagem": str(e)}), 400

# 2. Rota para registrar uma nova intenção de doação 

@app.post('/api/doacoes')

@swag_from('docstrings/criar_doacao.yml')

def criar_doacao():
    
    dados = request.get_json()
    if not dados:
        return jsonify({"mensagem": "Corpo da requisição deve ser um JSON válido."}), 400

    try:
        nova_doacao = donation_service.registrar_doacao(
            donor=dados.get("donor_id"),
            institution=dados.get("institution_id"),
            item_data=dados.get("item"),
            quantity=dados.get("quantity", 1),
            notes=dados.get("notes")
        )
        return jsonify(nova_doacao.to_dict()), 201

    except ValueError as e:
        return jsonify({"mensagem": str(e)}), 400


# 3 - Rota para listar doações (com filtros)

@app.get('/api/doacoes')

@swag_from('docstrings/listar_doacao.yml')

def listar_doacoes():
    status_filtro = request.args.get("status")
    donor_id_filtro = request.args.get("donor_id", type=int)
    institution_id_filtro = request.args.get("institution_id", type=int)

    doacoes = donation_service.listar_doacoes(
        status=status_filtro,
        donor_id=donor_id_filtro,
        institution_id=institution_id_filtro,
    )

    return jsonify([d.to_dict() for d in doacoes]), 200


# 4 - Rota para retornar detalhes de doação pelo ID

@app.get('/api/doacoes/<int:donation_id>')

@swag_from('docstrings/obter_doacao.yml')

def obter_doacao(donation_id: int):
    
    try:
        doacao = donation_service.obter_doacao(donation_id)
        return jsonify(doacao.to_dict()), 200
    except KeyError:
        return jsonify({"mensagem": f"Doação com ID {donation_id} não encontrada."}), 404


# 5 - Rota para atualizar o status de uma doação

@app.put('/api/doacoes/<int:donation_id>/status')

@swag_from('docstrings/atualizar_status_doacao.yml')

def atualizar_status_doacao(donation_id: int):
    
    dados = request.get_json()
    if not dados or "status" not in dados:
        return jsonify({"mensagem": "O campo 'status' é obrigatório no corpo da requisição."}), 400

    novo_status = dados.get("status")

    try:
        if novo_status == "confirmada":
            doacao_atualizada = donation_service.confirmar_doacao(donation_id)
        elif novo_status == "entregue":
            doacao_atualizada = donation_service.marcar_como_entregue(donation_id)
        elif novo_status == "cancelada":
            return jsonify({
                "mensagem": "Para cancelar uma doação, utilize o método HTTP DELETE na rota /api/doacoes/<id>."
            }), 400
        else:
            return jsonify({
                "mensagem": f"Status '{novo_status}' inválido. Valores aceitos: 'confirmada' ou 'entregue'."
            }), 400

        return jsonify(doacao_atualizada.to_dict()), 200

    except KeyError:
        return jsonify({"mensagem": f"Doação com ID {donation_id} não encontrada."}), 404
    except ValueError as e:
        return jsonify({"mensagem": str(e)}), 400


# 6 - Rota para cancelar uma doação

@app.delete('/api/doacoes/<int:donation_id>')

@swag_from('docstrings/cancelar_doacao.yml')

def cancelar_doacao(donation_id: int):
    dados = request.get_json(silent=True) or {}
    motivo = dados.get("motivo")

    try:
        doacao_cancelada = donation_service.cancelar_doacao(donation_id, motivo=motivo)
        return jsonify({
            "mensagem": "Doação cancelada com sucesso.",
            "doacao": doacao_cancelada.to_dict()
        }), 200

    except KeyError:
        return jsonify({"mensagem": f"Doação com ID {donation_id} não encontrada."}), 404
    except ValueError as e:
        return jsonify({"mensagem": str(e)}), 400


if __name__ == '__main__':
    app.run(debug=True, port=5000)
