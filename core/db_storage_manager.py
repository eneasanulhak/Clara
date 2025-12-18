# core/db_storage_manager.py

import logging
from extensions import db
from models import ChatConversation, UserData
from datetime import datetime

logger = logging.getLogger(__name__)

class DatabaseThreadStorageManager:
    """Gerencia o armazenamento e recuperação de histórico de conversas no banco de dados."""

    def __init__(self):
        logger.info("Inicializando DatabaseThreadStorageManager...")
        logger.info("DatabaseThreadStorageManager inicializado com sucesso.")

    def save_message(self, session_id: str, sender: str, message_text: str, user_identifier: str, tipo_chat: str = 'web'):
        """Salva uma mensagem no histórico de conversas."""
        try:
            normalized_sender = sender
            if sender == 'bot':
                normalized_sender = 'assistant'

            # Busca o user_data_id a partir do user_identifier
            user_data = UserData.query.filter_by(user_identifier=user_identifier).first()
            
            if not user_data:
                logger.error(f"Usuário não encontrado com user_identifier={user_identifier}")
                #raise ValueError(f"Usuário com identificador '{user_identifier}' não encontrado")
                
                new_message = ChatConversation(
                    session_id=session_id,
                    sender=normalized_sender,
                    message=message_text,
                    timestamp=datetime.utcnow(),
                    tipo_chat=tipo_chat
                )
            else:
                
                user_data_id = user_data.id

                new_message = ChatConversation(
                    session_id=session_id,
                    sender=normalized_sender,
                    message=message_text,
                    timestamp=datetime.utcnow(),
                    user_data_id=user_data_id,
                    tipo_chat=tipo_chat
                )
                
            db.session.add(new_message)
            db.session.commit()
            logger.debug(f"Mensagem salva no DB para session_id={session_id}, sender={normalized_sender}, user_data_id={user_data_id}, tipo_chat={tipo_chat}")
            return new_message.id
        except ValueError as e:
            db.session.rollback()
            logger.error(f"Erro de validação ao salvar mensagem: {e}")
            raise
        except Exception as e:
            db.session.rollback()
            logger.error(f"Erro ao salvar mensagem no DB para session_id={session_id}: {e}", exc_info=True)
            raise

    def load_history(self, session_id: str) -> list[dict]:
        """Carrega o histórico de conversas para um dado session_id."""
        try:
            # Ordena por timestamp para manter a ordem cronológica
            conversations = ChatConversation.query.filter_by(session_id=session_id).order_by(ChatConversation.timestamp).all()
            
            history = []
            for msg in conversations:
                # --- CORREÇÃO AQUI! ---
                # Comece com o valor do sender do banco de dados
                role_for_openai = msg.sender 
                
                # Se o sender do banco de dados for 'bot' (de registros antigos),
                # então ele deve ser mapeado para 'assistant' para a OpenAI.
                if role_for_openai == 'bot':
                    role_for_openai = 'assistant'
                # Se for 'user', ele permanece 'user'.
                # Se já for 'assistant' (de novos registros), ele permanece 'assistant'.
                
                history.append({"role": role_for_openai, "content": msg.message})
            
            logger.debug(f"Histórico carregado do DB para session_id={session_id}. Total de mensagens: {len(history)}")
            return history
        except Exception as e:
            # db.session.rollback() # Rollback não é necessário para operações de SELECT
            logger.error(f"Erro ao carregar histórico do DB para session_id={session_id}: {e}", exc_info=True)
            return []

    def clear_history(self, session_id: str):
        """Remove todo o histórico de conversas para um dado session_id."""
        try:
            ChatConversation.query.filter_by(session_id=session_id).delete()
            db.session.commit()
            logger.debug(f"Histórico limpo no DB para session_id={session_id}")
        except Exception as e:
            db.session.rollback()
            logger.error(f"Erro ao limpar histórico no DB para session_id={session_id}: {e}", exc_info=True)
            raise
