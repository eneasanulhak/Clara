import json
import re
import os
import logging
import uuid 

from openai import AuthenticationError, APIError, RateLimitError
from extensions import api_key
from core.chat_completion_manager import ChatCompletionManager
from core.utils import load_system_prompt_content
# from core.storage_manager import FileThreadStorageManager # <-- REMOVER: Não usaremos mais o gerenciador de arquivos
from core.db_storage_manager import DatabaseThreadStorageManager # <<<<< MODIFICAÇÃO: Importa o novo gerenciador de DB

logger = logging.getLogger(__name__)

SYSTEM_PROMPT_FILE_PATH = "prompts/intencao_prompt.md"

class IntencaoService:
    
    JSON_PATTERN = re.compile(r'{"intencao":"(cotacao|coleta|outro|informacao_site)"}\s*$')

    def __init__(self):
        logger.info("Inicializando IntencaoService...")
        
        _system_prompt_content = load_system_prompt_content(
            file_path=SYSTEM_PROMPT_FILE_PATH, 
            service_name="IntencaoService"
        )

        self.chat_manager = ChatCompletionManager(
            api_key=api_key
        )
        self._system_prompt_content = _system_prompt_content 
        
        # Inicializa o gerenciador de armazenamento de banco de dados <<<<< MODIFICAÇÃO
        self.storage_manager = DatabaseThreadStorageManager() 

        logger.info("IntencaoService inicializado com sucesso.")

    def process_message(self, user_message: str, user_identifier: str, tipo_chat : str, thread_id: str | None = None) -> dict:
        logger.info("----IntencaoService: Processando mensagem----")

        if not user_message or not user_message.strip():
             logger.warning("IntencaoService: Mensagem do usuário vazia. Não processando.")
             return {
                 "response": "Por favor, digite uma mensagem.",
                 "intencao": None,
                 "thread_id": thread_id 
             }

        current_thread_id = thread_id if thread_id is not None else str(uuid.uuid4())

        try:
            self.storage_manager.save_message(current_thread_id, 'user', user_message, user_identifier, tipo_chat)
            
            history_for_this_thread = self.storage_manager.load_history(current_thread_id)

            assistant_response_content, _, updated_history = self.chat_manager.get_chat_completion(
                user_message=user_message,
                thread_id=current_thread_id,
                system_prompt_content=self._system_prompt_content,
                conversation_history=history_for_this_thread 
            )
            
            self.storage_manager.save_message(current_thread_id, 'assistant', user_message, user_identifier, tipo_chat)
            
            match = self.JSON_PATTERN.search(assistant_response_content)
            print("JSON:", match)
            extracted_intencao = None
            assistant_text_only = assistant_response_content

            if match:
                json_string = match.group(0)
                try:
                    json_payload = json.loads(json_string)
                    extracted_intencao = json_payload.get("intencao")
                    assistant_text_only = assistant_response_content[:match.start()].strip()
                    assistant_text_only = re.sub(r'\s*✅?\s*$', '', assistant_text_only).strip()
                    logger.info(f"IntencaoService: Intenção extraída: {extracted_intencao}")
                except json.JSONDecodeError:
                    logger.warning(f"IntencaoService: JSON mal formatado encontrado na resposta da OpenAI: {json_string}")
                    extracted_intencao = None
            else:
                logger.debug("IntencaoService: Nenhum JSON de intenção encontrado na resposta.")

            logger.info("----IntencaoService: Mensagem processada com sucesso----")
            return {
                "response": assistant_text_only,
                "intencao": extracted_intencao,
                "thread_id": current_thread_id
            }

        except (AuthenticationError, RateLimitError, APIError) as e:
            logger.error(f"IntencaoService: Erro da API OpenAI: {e}", exc_info=True) # Adicionado log de erro
            raise e
        except Exception as e:
            logger.critical(f"IntencaoService: Ocorreu um erro inesperado: {e}", exc_info=True)
            raise e