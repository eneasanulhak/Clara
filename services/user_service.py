# services/user_service.py
import logging
import re # Importa o módulo de expressões regulares
from extensions import db
from models import UserData
from typing import Optional

logger = logging.getLogger(__name__)

class UserService:
    def __init__(self):
        logger.info("Inicializando UserService...")
        pass

    def _clean_phone_number(self, phone_str: Optional[str]) -> Optional[str]:
        """
        Remove todos os caracteres não numéricos de uma string de telefone.
        Retorna None se a entrada for None ou vazia após a limpeza.
        """
        if not phone_str:
            return None
        cleaned_phone = re.sub(r'\D', '', phone_str) # Remove tudo que não for dígito
        return cleaned_phone if cleaned_phone else None # Retorna None se ficar vazio

    def get_or_create_user(self, user_identifier: str, name: Optional[str] = None, email: Optional[str] = None, phone: Optional[str] = None) -> UserData:
        """
        Busca um usuário. Se não encontrar, cria um novo.
        Atualiza dados básicos se fornecidos e o usuário já existir.
        Limpa o número de telefone antes de salvar.

        ATENÇÃO: Conforme solicitado, neste momento, o campo 'user_identifier'
        do banco de dados será mantido IGUAL ao campo 'phone' do banco de dados.
        Isso implica que o 'user_identifier' (argumento) é tratado como um número de telefone
        e será limpo para servir como identificador primário no DB.
        """
        if not user_identifier:
            logger.error("get_or_create_user: user_identifier é nulo ou vazio. É um campo mandatório.")
            raise ValueError("Identificador de usuário é obrigatório.")

        # 1. Limpar o 'user_identifier' do argumento.
        #    Assumimos que, para este momento, ele representa o número de telefone do usuário.
        cleaned_primary_identifier = self._clean_phone_number(user_identifier)
        if not cleaned_primary_identifier:
            logger.error(f"get_or_create_user: O user_identifier '{user_identifier}' não pode ser limpo como número de telefone válido.")
            raise ValueError("Identificador de usuário inválido (não é um número de telefone válido).")
        
        # O identificador para buscar/armazenar no DB será o 'cleaned_primary_identifier'
        user_data = UserData.query.filter_by(user_identifier=cleaned_primary_identifier).first()

        updated = False 

        if not user_data:
            logger.info(f"Criando novo UserData para identifier: {cleaned_primary_identifier}")
            user_data = UserData(
                user_identifier=cleaned_primary_identifier, # user_identifier (DB) recebe o telefone limpo
                name=name,
                email=email,
                phone=cleaned_primary_identifier # phone (DB) também recebe o telefone limpo
            )
            db.session.add(user_data)
            updated = True
            logger.info(f"UserData criado com sucesso para: {cleaned_primary_identifier}")
        else:
            logger.info(f"UserData existente encontrado para identifier: {cleaned_primary_identifier}")
            
            # Atualiza 'name'
            if name and user_data.name != name:
                user_data.name = name
                updated = True
            
            # Atualiza 'email'
            if email and user_data.email != email:
                user_data.email = email
                updated = True
            
            # Conforme a requisição: campo user_identifier (DB) e phone (DB) são o mesmo.
            # Ambos devem ser o 'cleaned_primary_identifier' neste momento.
            # Se já forem iguais, não faz nada para evitar commits desnecessários.
            if user_data.phone != cleaned_primary_identifier or user_data.user_identifier != cleaned_primary_identifier:
                user_data.phone = cleaned_primary_identifier
                user_data.user_identifier = cleaned_primary_identifier # Força a serem iguais
                updated = True
            # Note: O argumento `phone` passado para a função é ignorado na atualização dos campos `user_identifier` e `phone` do DB,
            # pois a lógica prioriza o `user_identifier` (argumento da função) como a fonte da verdade para o telefone limpo.

        if updated:
            try:
                db.session.commit()
                logger.debug("Transação de usuário commitada com sucesso.")
            except Exception as e:
                db.session.rollback()
                logger.error(f"Erro ao commitar UserData para {cleaned_primary_identifier}: {e}", exc_info=True)
                raise e
        else:
            logger.debug(f"Nenhuma atualização necessária para UserData {cleaned_primary_identifier}.")

        return user_data
