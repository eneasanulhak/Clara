from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from services.intencao_service import IntencaoService
from openai import AuthenticationError, APIError, RateLimitError
import logging # Importe logging

# Configure logging para o endpoint
logger = logging.getLogger(__name__)

intencao_bp = Blueprint('intencao', __name__)

# A instância do serviço deve ser criada uma vez, se o Flask for configurado para isso
# Para Gunicorn, esta linha geralmente é executada uma vez por worker.
# Se você tiver problemas com multiple initializations, pode precisar de um singleton pattern
# ou mover a criação para um factory.
intention_service = IntencaoService()

@intencao_bp.route('/intencao', methods=['POST'])
@jwt_required()
def handle_intention_chat():
    logger.info("***** INICIA THREAD - Requisição de Intenção *****")
    current_user = get_jwt_identity() # Exemplo de uso, mantido.

    data = request.json
    user_message = data.get('message')
    thread_id = data.get('thread_id')
    user_identifier = data.get('user_identifier')
    tipo_chat = data.get('tipo_chat')
    

    if not user_message:
        logger.warning("Mensagem do usuário não fornecida na rota /intencao.")
        return jsonify({"error": "Mensagem do usuário não fornecida"}), 400

    try:
        result = intention_service.process_message(user_message, user_identifier, tipo_chat, thread_id)
        logger.info("----FIM THREAD - Requisição de Intenção----")
        return jsonify(result), 200

    except AuthenticationError as e:
        logger.critical(f"Erro de Autenticação com a OpenAI na rota /intencao: {e}")
        return jsonify({"error": "Erro de Autenticação com a OpenAI. Verifique sua chave de API."}), 500
    except RateLimitError as e:
        logger.error(f"Erro de Rate Limit da OpenAI na rota /intencao: {e}")
        return jsonify({"error": "Limite de requisições da OpenAI atingido. Tente novamente mais tarde."}), 429 # Too Many Requests
    except APIError as e:
        logger.critical(f"Erro geral da API OpenAI na rota /intencao: {e}")
        # Acessa user_message se existir, para um erro mais amigável
        error_message = getattr(e, 'user_message', str(e))
        return jsonify({"error": f"Erro da API OpenAI: {error_message}"}), 500
    except TimeoutError as e:
        logger.error(f"Timeout ao processar a mensagem na rota /intencao: {e}")
        return jsonify({"error": "Tempo limite excedido ao processar sua solicitação. Por favor, tente novamente."}), 504 # Gateway Timeout
    except Exception as e:
        logger.critical(f"Ocorreu um erro inesperado na rota /intencao: {e}", exc_info=True) # exc_info=True para logar o traceback
        return jsonify({"error": f"Ocorreu um erro interno ao processar sua mensagem: {str(e)}"}), 500
