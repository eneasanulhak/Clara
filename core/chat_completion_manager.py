# common/chat_completion_manager.py (Verifique se é parecido com isto)
import logging
from openai import OpenAI, AuthenticationError, APIError, RateLimitError

logger = logging.getLogger(__name__)

# Definir um limite de tokens para o histórico de conversa.
# Este é um valor de exemplo, ajuste conforme o modelo e custo desejado.
# gpt-4o tem 128k de contexto, gpt-3.5-turbo pode ter 4k, 16k, etc.
# Este limite se refere aos tokens *totais* que serão enviados à API, incluindo system prompt e mensagem atual.
MODEL_TOKEN_LIMIT = 16385 # Exemplo para gpt-3.5-turbo (ajuste para seu modelo principal)

class ChatCompletionManager:
    def __init__(self, api_key: str, model_name: str = "gpt-3.5-turbo", max_response_tokens: int = 1000):
        self.client = OpenAI(api_key=api_key)
        self.model_name = model_name
        self.max_response_tokens = max_response_tokens
        logger.info(f"ChatCompletionManager initialized with model: {self.model_name}")

    def _trim_history(self, messages: list[dict], token_limit: int) -> list[dict]:
        """
        Trims the conversation history to fit within the token_limit.
        Prioritizes the system message and recent user/assistant messages.
        """
        trimmed_messages = []
        current_tokens = 0

        # Estimate tokens (a real tokenizer is better, but this is a quick estimate)
        # 4 tokens per character is a very rough estimate, adjust if needed
        def count_tokens_rough(text):
            return len(text) // 4 + 1 if text else 0

        # Add system message first, if present
        if messages and messages[0]['role'] == 'system':
            system_message = messages[0]
            system_tokens = count_tokens_rough(system_message['content'])
            if system_tokens < token_limit:
                trimmed_messages.append(system_message)
                current_tokens += system_tokens
            else:
                # If system message alone exceeds limit, something is wrong or it needs truncation too
                logger.warning(f"System message alone exceeds token limit: {system_tokens} > {token_limit}")
                # For simplicity, we'll still add it, assuming it's critical
                trimmed_messages.append(system_message)
                current_tokens += system_tokens


        # Add recent user/assistant messages until limit is reached
        # Iterate from most recent messages (excluding system message if already added)
        messages_to_consider = messages[1:] if messages and messages[0]['role'] == 'system' else messages

        # Reverse to add most recent first
        for msg in reversed(messages_to_consider):
            msg_tokens = count_tokens_rough(msg['content'])
            # We also need to account for role tokens and message overhead (approx 4 tokens per message)
            if current_tokens + msg_tokens + 4 < token_limit:
                trimmed_messages.insert(1 if messages and messages[0]['role'] == 'system' else 0, msg) # Insert after system or at beginning
                current_tokens += msg_tokens + 4
            else:
                logger.debug(f"Truncating history: current_tokens={current_tokens}, msg_tokens={msg_tokens}, token_limit={token_limit}")
                break # Stop adding messages if limit is about to be exceeded

        logger.debug(f"Original message count: {len(messages)}, Trimmed message count: {len(trimmed_messages)}, Estimated tokens: {current_tokens}")
        return trimmed_messages

    def get_chat_completion(self, user_message: str, thread_id: str | None, system_prompt_content: str, conversation_history: list[dict]) -> tuple[str, str, list[dict]]:
        
        # Prepare messages for API call
        messages = []

        # Add system prompt
        if system_prompt_content:
            messages.append({"role": "system", "content": system_prompt_content})
        
        # Add conversation history
        messages.extend(conversation_history)
        
        # Add current user message
        messages.append({"role": "user", "content": user_message})

        # Trim history if necessary
        # The MODEL_TOKEN_LIMIT here should be the full context window size minus space for the system prompt itself,
        # and minus the max_response_tokens, plus some buffer for roles/overhead.
        # A safer heuristic is to keep MODEL_TOKEN_LIMIT smaller than the actual model capacity.
        trimmed_messages = self._trim_history(messages, MODEL_TOKEN_LIMIT - self.max_response_tokens - 100) # Subtract expected response tokens and a buffer

        try:
            logger.info(f"Calling OpenAI API with model: {self.model_name} and {len(trimmed_messages)} messages.")
            chat_completion = self.client.chat.completions.create(
                model=self.model_name,
                messages=trimmed_messages,
                max_tokens=self.max_response_tokens,
                temperature=0.7
            )
            assistant_response_content = chat_completion.choices[0].message.content
            
            # Update history with user message and assistant response
            # Only if this is a continuous conversation (thread_id provided)
            # For `IntencaoService` (Orquestrador) when detecting intent, thread_id will be None, so history won't be updated here.
            updated_history = list(conversation_history) # Create a copy to modify
            updated_history.append({"role": "user", "content": user_message})
            updated_history.append({"role": "assistant", "content": assistant_response_content})

            logger.info("OpenAI API call successful.")
            return assistant_response_content, chat_completion.id, updated_history
        
        except AuthenticationError as e:
            logger.error(f"OpenAI Authentication Error: {e}")
            raise e
        except RateLimitError as e:
            logger.error(f"OpenAI Rate Limit Exceeded: {e}")
            raise e
        except APIError as e:
            logger.error(f"OpenAI API Error: {e}")
            raise e
        except Exception as e:
            logger.critical(f"Unexpected error during OpenAI API call: {e}", exc_info=True)
            raise e
