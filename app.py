import os
from datetime import timedelta
from flask import Flask
from extensions import BLOCKLIST, jwt, db, migrate
from api import principal_bp, auth_bp, intencao_bp, cotacao_bp, user_bp

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
    "DATABASE_URL",
    "postgresql://chatbot_user:chatbot_user@localhost:5432/chatbot"
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False # Desativa um recurso que consome muita memória

db.init_app(app) 
migrate.init_app(app, db)

app.config["JWT_SECRET_KEY"] = os.environ.get("JWT_SECRET_KEY", "sua-chave-super-secreta-de-desenvolvimento")
app.config["JWT_BLACKLIST_ENABLED"] = True
app.config["JWT_BLACKLIST_TOKEN_CHECKS"] = ["access", "refresh"]
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)

jwt.init_app(app)

@jwt.token_in_blocklist_loader
def check_if_token_in_blocklist(jwt_header, jwt_payload):
    jti = jwt_payload["jti"]
    return jti in BLOCKLIST

app.register_blueprint(principal_bp)
app.register_blueprint(intencao_bp, url_prefix='/api')
app.register_blueprint(cotacao_bp, url_prefix='/api')
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(user_bp, url_prefix='/api')

if __name__ == '__main__':
    print("Para rodar em desenvolvimento: app.run(debug=True, host='0.0.0.0', port=5000)")
    print("Para produção, use Gunicorn e Nginx.")
    app.run(debug=True, host='0.0.0.0', port=5000)