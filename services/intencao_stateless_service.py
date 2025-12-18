from openai import OpenAI, AuthenticationError, APIError, RateLimitError
import json
import re
import os
from extensions import api_key

JSON_PATTERN = re.compile(r'{"intencao":"(cotacao|coleta|outro|informacao_site)"}\s*$')

class IntentionStatelessService:

    PROMPT_FILE_PATH = "intencao_prompt.md"

    def __init__(self):
        
        self.client = OpenAI(api_key=api_key)

        try:
          
            with open("prompts/" + self.PROMPT_FILE_PATH, 'r', encoding='utf-8') as f:
                self.system_prompt_content = f.read()
            print(f"Prompt do sistema carregado com sucesso de: {self.PROMPT_FILE_PATH}")

        except FileNotFoundError:
            print(f"ERRO: Arquivo de prompt não encontrado: {self.PROMPT_FILE_PATH}")
            raise FileNotFoundError(f"Arquivo de prompt não encontrado: {self.PROMPT_FILE_PATH}")
        except Exception as e:
            print(f"ERRO ao carregar o arquivo de prompt {self.PROMPT_FILE_PATH}: {e}")
            raise e 

    def process_message(self, user_message: str, conversation_history: list) -> dict:
        current_history = list(conversation_history)
        current_history.append({"role": "user", "content": user_message})
        messages_for_api = [{"role": "system", "content": self.system_prompt_content}] + current_history

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages_for_api,
                temperature=0.7 
                # max_tokens=... # Opcional: Limitar o tamanho da resposta
            )

            assistant_response_content = response.choices[0].message.content
            match = JSON_PATTERN.search(assistant_response_content)
            extracted_intencao = None
            assistant_text_only = assistant_response_content

            if match:
                json_string = match.group(0)
                try:
                    json_payload = json.loads(json_string)
                    extracted_intencao = json_payload.get("intencao")
                    assistant_text_only = assistant_response_content[:match.start()].strip()
                    assistant_text_only = re.sub(r'\s*✅?\s*$', '', assistant_text_only).strip()

                except json.JSONDecodeError:
                    print(f"AVISO: JSON mal formatado encontrado na resposta da OpenAI: {json_string}")
                    extracted_intencao = None

            current_history.append({"role": "assistant", "content": assistant_text_only})
            return {
                "response": assistant_text_only,
                "intencao": extracted_intencao,
                "history": current_history # Retorna o histórico atualizado
            }

        except AuthenticationError as e:
            print(f"Erro de Autenticação com a OpenAI: {e}")
            raise e # Re-lança para ser tratado na rota
        except RateLimitError as e:
             print(f"Erro de Rate Limit da OpenAI: {e}")
             raise e # Re-lança para ser tratado na rota
        except APIError as e:
            print(f"Erro geral da API OpenAI: {e}") # Inclui outros erros como bad requests, etc.
            raise e # Re-lança para ser tratado na rota
        except Exception as e:
            # Re-lança qualquer outra exceção inesperada
            print(f"Ocorreu um erro inesperado no serviço: {e}")
            raise e