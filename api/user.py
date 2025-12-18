# routes/user_api_blueprint.py (Exemplo de nome de arquivo)
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity # Assumindo que você ainda usa JWT para identificar o usuário
from services.user_service import UserService
import logging

logger = logging.getLogger(__name__)

user_bp = Blueprint('user', __name__)
user_service = UserService() # Instancia o UserService aqui

@user_bp.route('/register-user', methods=['POST'])
@jwt_required() # Ou adapte conforme sua estratégia de autenticação/identificação inicial
def register_or_update_user():
    logger.info("***** INICIA THREAD - Requisição de Registro/Atualização de Usuário *****")
    
    # O user_identifier pode vir do JWT ou do corpo da requisição, dependendo do fluxo
    # Para o Typebot, você pode decidir se ele passa um ID que ele gerencia,
    # ou se você espera um JWT que você mesmo emitiu após alguma autenticação inicial.
    # Por enquanto, vamos manter via JWT para consistência, mas esteja ciente da flexibilidade.
    current_user_identifier = get_jwt_identity() 

    data = request.json
    name = data.get('name')
    email = data.get('email')
    phone = data.get('phone')

    if not current_user_identifier:
        logger.warning("user_identifier não fornecido (via JWT ou corpo da requisição) para registro de usuário.")
        return jsonify({"error": "Identificador de usuário é obrigatório."}), 400

    try:
        user_db_entry = user_service.get_or_create_user(
            user_identifier=phone,
            name=name,
            email=email,
            phone=phone
        )
        logger.info(f"Usuário registrado/atualizado com sucesso: ID {user_db_entry.id}, Identifier {user_db_entry.user_identifier}")
        return jsonify({
            "message": "Dados do usuário registrados/atualizados com sucesso.",
            "user_id": user_db_entry.id,
            "user_identifier": user_db_entry.user_identifier
        }), 200

    except Exception as e:
        logger.critical(f"Erro inesperado ao registrar/atualizar usuário: {e}", exc_info=True)
        return jsonify({"error": f"Ocorreu um erro interno ao processar sua solicitação: {str(e)}"}), 500
