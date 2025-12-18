# services/cotacao_service.py
import os
import logging
import uuid 

from openai import AuthenticationError, APIError, RateLimitError
from extensions import api_key 
from services.cotacao_regras_ssw_service import CotacaoRegraSSWService
from core.chat_completion_manager import ChatCompletionManager
from core.utils import load_system_prompt_content
from core.storage_manager import FileThreadStorageManager # <-- NOVO: Importa o gerenciador de arquivos

logger = logging.getLogger(__name__)

SYSTEM_PROMPT_FILE_PATH = "prompts/cotacao_prompt.md"

class CotacaoService:

    def __init__(self):
        logger.info("Inicializando CotacaoService...")
        
        _system_prompt_content = load_system_prompt_content(
            file_path=SYSTEM_PROMPT_FILE_PATH, 
            service_name="CotacaoService"
        )

        self.chat_manager = ChatCompletionManager(
            api_key=api_key
        )
        self._system_prompt_content = _system_prompt_content 

        # Inicializa o gerenciador de armazenamento de arquivos
        self.storage_manager = FileThreadStorageManager(storage_directory="threads") 

        logger.info("CotacaoService inicializado com sucesso.")
    
    def integracao(self, assistant_message_content: str):
        logger.info("CotacaoService: Função de integração chamada.")    
        logger.debug(f"CotacaoService: Conteúdo para integração: {assistant_message_content}")
        ssw_service_instance = CotacaoRegraSSWService()
        ssw_service_instance.process(assistant_message_content)
        
    def process_message(self, user_message: str, user_identifier: str, tipo_chat : str, thread_id: str | None = None) -> dict:
        logger.info("----CotacaoService: Processando mensagem de cotação----")

        if not user_message or not user_message.strip():
             logger.warning("CotacaoService: Mensagem do usuário vazia. Não processando.")
             return {
                 "response": "Por favor, digite uma mensagem válida para cotação.",
                 "thread_id": thread_id 
             }

        current_thread_id = thread_id if thread_id is not None else str(uuid.uuid4())

        # --- CARREGAR HISTÓRICO USANDO FileThreadStorageManager ---
        history_for_this_thread = self.storage_manager.load_history(current_thread_id)

        try:
            assistant_response_content, _, updated_history = self.chat_manager.get_chat_completion(
                user_message=user_message,
                thread_id=current_thread_id,
                system_prompt_content=self._system_prompt_content,
                conversation_history=history_for_this_thread 
            )
            
            # --- SALVAR HISTÓRICO ATUALIZADO USANDO FileThreadStorageManager ---
            self.storage_manager.save_history(current_thread_id, updated_history)
            
            self.integracao(assistant_response_content)
            
            logger.info("----CotacaoService: Mensagem de cotação processada com sucesso----")
            return {
                "response": assistant_response_content,
                "thread_id": current_thread_id 
            }

        except (AuthenticationError, RateLimitError, APIError) as e:
            raise e
        except Exception as e:
            logger.critical(f"CotacaoService: Ocorreu um erro inesperado: {e}", exc_info=True)
            raise e
