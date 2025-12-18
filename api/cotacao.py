from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from services.cotacao_service import CotacaoService
from openai import AuthenticationError, APIError, RateLimitError

cotacao_bp = Blueprint('cotacao', __name__)

cotacao_service = CotacaoService()

@cotacao_bp.route('/cotacao', methods=['POST'])
@jwt_required()
def handle_chat():

    print("----------------------------------")
    print("***** INICIA THREAD ****")
    print("----------------------------------")
    current_user = get_jwt_identity() 

    data = request.json
    user_message = data.get('message')
    thread_id = data.get('thread_id')
    user_identifier = data.get('user_identifier')
    tipo_chat = data.get('tipo_chat')
    
    if not user_message:
        return jsonify({"error": "Mensagem do usuário não fornecida"}), 400

    try:
        result = cotacao_service.process_message(user_message, user_identifier, tipo_chat, thread_id)
        print("------FIM THREAD-----")
        return jsonify(result), 200

    except AuthenticationError as e:
        print(f"Erro de Autenticação com a OpenAI na rota: {e}")
        return jsonify({"error": "Erro de Autenticação com a OpenAI. Verifique sua chave de API."}), 500
    except RateLimitError as e:
        print(f"Erro de Rate Limit da OpenAI na rota: {e}")
        return jsonify({"error": "Limite de requisições da OpenAI atingido. Tente novamente mais tarde."}), 429 # Too Many Requests
    except APIError as e:
        print(f"Erro geral da API OpenAI na rota: {e}")
        return jsonify({"error": f"Erro da API OpenAI: {e.user_message if hasattr(e, 'user_message') else str(e)}"}), 500
    except TimeoutError as e:
        print(f"Timeout ao processar a mensagem na rota: {e}")
        return jsonify({"error": "Tempo limite excedido ao processar sua solicitação. Por favor, tente novamente."}), 504 # Gateway Timeout
    except Exception as e:
        print(f"Ocorreu um erro inesperado na rota /intencao: {e}")
        return jsonify({"error": "Ocorreu um erro interno ao processar sua mensagem.\n" + e}), 500

