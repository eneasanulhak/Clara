# common/utils.py
import os
import logging

logger = logging.getLogger(__name__)

def load_system_prompt_content(file_path: str, service_name: str) -> str:
    """
    Carrega o conteúdo de um arquivo de prompt de sistema.

    Args:
        file_path (str): O caminho para o arquivo .md do prompt.
        service_name (str): O nome do serviço que está carregando o prompt, para logs.

    Returns:
        str: O conteúdo do arquivo.

    Raises:
        FileNotFoundError: Se o arquivo especificado não for encontrado.
        Exception: Para outros erros durante a leitura do arquivo.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        logger.info(f"{service_name}: Prompt de sistema carregado com sucesso de '{file_path}'.")
        return content
    except FileNotFoundError:
        logger.critical(f"ERRO FATAL: Arquivo de prompt do sistema para {service_name} não encontrado: '{file_path}'")
        raise FileNotFoundError(f"Arquivo de prompt '{file_path}' não encontrado.")
    except Exception as e:
        logger.critical(f"ERRO FATAL: Falha ao ler o arquivo de prompt do sistema para {service_name}: {e}")
        raise Exception(f"Falha ao ler o arquivo de prompt '{file_path}': {e}")
