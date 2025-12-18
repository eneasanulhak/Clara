
from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, get_jwt, jwt_required, JWTManager
from extensions import BLOCKLIST, logger

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['POST'])
def login():
    username = request.json.get("username", None)
    password = request.json.get("password", None)
    
    logger.info("Inicia Login")

    # *** Lógica de Verificação de Credenciais ***
    # Aqui você deve verificar no seu banco de dados se o username e password são válidos.
    # Por exemplo:
    # user = get_user_from_db(username)
    # if user and check_password_hash(user.password_hash, password):
    #     access_token = create_access_token(identity=username) # Usa o username como 'identity' no token
    #     return jsonify(access_token=access_token)
    # else:
    #     return jsonify({"msg": "Bad username or password"}), 401
    # *** Fim da Lógica de Verificação ***

    # Exemplo SIMPLIFICADO APENAS para demonstração:
    # Em um aplicativo real, NÃO use esta verificação fixa!
    if username != "test" or password != "test": # Substitua por sua lógica real
        return jsonify({"msg": "Bad username or password"}), 401

    access_token = create_access_token(identity=username)
    return jsonify({"access_token":access_token,"user": username})

@auth_bp.route("/logout", methods=["POST"])
@jwt_required() 
def logout():
     jti = get_jwt()["jti"] 
     BLOCKLIST.add(jti)
     return jsonify(msg="JWT revoked")