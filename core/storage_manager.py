# common/storage_manager.py
import os
import json
import logging

logger = logging.getLogger(__name__)

class FileThreadStorageManager:
    """
    Gerencia o armazenamento e recuperação do histórico de conversas em arquivos.
    Cada thread (identificada por um thread_id) terá seu próprio arquivo JSON.
    """
    def __init__(self, storage_directory: str = "threads"):
        self.storage_directory = storage_directory
        # Garante que o diretório de armazenamento exista
        os.makedirs(storage_directory, exist_ok=True)
        logger.info(f"FileThreadStorageManager inicializado. Diretório de armazenamento: '{self.storage_directory}'")

    def _get_file_path(self, thread_id: str) -> str:
        """Retorna o caminho completo para o arquivo de histórico de uma thread."""
        return os.path.join(self.storage_directory, f"{thread_id}.json")

    def load_history(self, thread_id: str) -> list[dict]:
        """
        Carrega o histórico de conversa de um arquivo para um dado thread_id.
        Retorna uma lista vazia se o arquivo não existir ou for inválido.
        """
        file_path = self._get_file_path(thread_id)
        if not os.path.exists(file_path):
            logger.debug(f"Histórico não encontrado para thread '{thread_id}'. Criando novo.")
            return []
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                history = json.load(f)
                if not isinstance(history, list): # Garante que é uma lista de mensagens
                    raise ValueError("Conteúdo do histórico inválido: não é uma lista.")
                logger.debug(f"Histórico carregado para thread '{thread_id}' do arquivo '{file_path}'.")
                return history
        except (json.JSONDecodeError, ValueError) as e:
            logger.error(f"Erro ao ler ou parsear histórico para thread '{thread_id}' do arquivo '{file_path}': {e}. Retornando histórico vazio.")
            return []
        except Exception as e:
            logger.error(f"Erro inesperado ao carregar histórico para thread '{thread_id}' do arquivo '{file_path}': {e}. Retornando histórico vazio.")
            return []

    def save_history(self, thread_id: str, history: list[dict]):
        """
        Salva o histórico de conversa (lista de mensagens) em um arquivo JSON
        para um dado thread_id.
        """
        file_path = self._get_file_path(thread_id)
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(history, f, indent=2, ensure_ascii=False)
            logger.debug(f"Histórico salvo para thread '{thread_id}' no arquivo '{file_path}'.")
        except Exception as e:
            logger.error(f"Erro ao salvar histórico para thread '{thread_id}' no arquivo '{file_path}': {e}")
