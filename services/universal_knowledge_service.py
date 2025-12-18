# services/universal_knowledge_service.py
import logging
import os
import json
from typing import Optional
from core.chat_completion_manager import ChatCompletionManager
from extensions import api_key 
from core.utils import load_system_prompt_content 

logger = logging.getLogger(__name__)

# Caminhos para os arquivos de base de conhecimento e prompt de sistema
UNIVERSAL_KNOWLEDGE_CONTENT_FILE_PATH = "prompts/universal_knowledge_content.md" 
SYSTEM_PROMPT_FILE_PATH_UNIVERSAL_KNOWLEDGE = "prompts/universal_knowledge_prompt.md"

class UniversalKnowledgeService:
    def __init__(self):
        logger.info("Initializing UniversalKnowledgeService...")

        try:
            with open(UNIVERSAL_KNOWLEDGE_CONTENT_FILE_PATH, "r", encoding="utf-8") as f:
                self.aceville_knowledge_text = f.read()
            logger.info(f"Loaded universal knowledge text from {UNIVERSAL_KNOWLEDGE_CONTENT_FILE_PATH}.")
        except FileNotFoundError:
            logger.error(f"Universal knowledge content file not found at {UNIVERSAL_KNOWLEDGE_CONTENT_FILE_PATH}. Universal knowledge will be limited.")
            self.aceville_knowledge_text = ""
        except Exception as e:
            logger.error(f"Error loading universal knowledge text: {e}", exc_info=True)
            self.aceville_knowledge_text = ""

        self.universal_system_prompt_content = load_system_prompt_content(
            file_path=SYSTEM_PROMPT_FILE_PATH_UNIVERSAL_KNOWLEDGE,
            service_name="UniversalKnowledgeService_LLM"
        )
        
        self.chat_manager_universal = ChatCompletionManager(
            api_key=api_key
        )

        self.direct_answer_keywords = {
            "telefone": "Nosso telefone principal é (47) 3130-7350. Para filiais, temos: Matriz Joinville (47) 3130-7350, São Paulo (11) 2085-7233, Jundiaí (11) 4961-0063 / 95114.0869 / 95114.0824, Curitiba (41) 3266-0484, São Bento do Sul (47) 3633-2892, Jaraguá do Sul (47) 3275-1396, Blumenau (47) 3338-4042, Timbó (47) 3344-0153, Itajaí (47) 3344-0153, Florianópolis (48) 3246-9635, Tubarão (48) 3053-0722, Criciúma (48) 3437-7337, Chapecó (47) 3130-7350, Lages (49) 3224-1484, Rio do Sul (47) 3300-0518, Novo Hamburgo (51) 3369-5540, Goiás e Brasília (47) 3130-7350, Rio de Janeiro (47) 3130-7350, Sul de Minas (47) 3130-7350.",
            "endereço": "A matriz da Aceville Transportes está localizada na Serv. Miguel Ângelo, 113, Vila Nova, Joinville SC, Cep: 89237-007.",
            "serviços": "A Aceville Transportes é especializada em cargas fracionadas e cargas fechadas/lotação.",
            "história": "A Aceville Transportes foi fundada em 1989 por Ari Rabaiolli e Claci Fátima Oro. Ari, natural de Erechim (RS), veio de uma família humilde e ascendeu na carreira bancária antes de fundar a empresa com apenas um caminhão. A empresa cresceu rapidamente, expandindo para diversas filiais e construindo terminais próprios.",
            "fundador": "O fundador da Aceville Transportes é Ari Rabaiolli, que a criou em 1989 junto com sua ex-esposa, Claci Fátima Oro.",
            "frota": "Atualmente, a Aceville Transportes possui uma frota de 180 veículos próprios e 80 terceirizados.",
            "colaboradores": "A empresa tem mais de 800 colaboradores diretos e indiretos.",
            "municípios atendidos": "A Aceville Transportes está presente em 2.386 municípios.",
            "regiões atendidas": "A Aceville ampliou sua atuação, atendendo 100% do Paraná, Rio Grande do Sul, e expandindo para São Paulo, Goiás, Distrito Federal, Rio de Janeiro e Sul de Minas Gerais.",
            "clara": "Clara é a assistente virtual da Aceville, equipada com inteligência artificial para atendimento e rastreamento.",
            "anos de história": "A Aceville Transportes tem 35 anos de história (fundada em 1989).",
            "ari rabaiolli": "Ari Rabaiolli é o fundador da Aceville Transportes. Natural de Erechim (RS), ascendeu na carreira bancária e fundou a empresa em 1989. Também atuou como presidente da Fetrancesc, do Conselho Regional do SEST SENAT em Santa Catarina, e cofundador da Transpocred.",
            "daniela rabaiolli": "Daniela Rabaiolli, filha de Ari e Claci, ingressou na empresa em 2015 e se tornou diretora em 2020."
        }
        
        self.keywords_map_direct = {
            "telefone": ["telefone", "contato", "ligar", "fones", "números"],
            "endereço": ["endereço", "localização", "onde fica", "visitar", "matriz"],
            "serviços": ["serviços", "o que fazem", "cargas", "tipo de carga", "fretes"],
            "história": ["história", "fundação", "trajetória", "quando nasceu", "origem"],
            "fundador": ["fundador", "quem fundou", "criador"],
            "frota": ["frota", "quantos caminhões", "veículos", "tamanho da frota"],
            "colaboradores": ["colaboradores", "funcionários", "equipe", "quantas pessoas trabalham"],
            "municípios atendidos": ["municípios", "cidades atendidas", "cobertura municipal"],
            "regiões atendidas": ["regiões", "estados atendidos", "abrangência", "atuação geográfica"],
            "clara": ["clara", "assistente virtual", "ia"],
            "anos de história": ["quantos anos", "idade da empresa"],
            "ari rabaiolli": ["ari rabaiolli", "ari"],
            "daniela rabaiolli": ["daniela rabaiolli", "daniela"]
        }

        logger.info("UniversalKnowledgeService initialized.")

    def get_answer(self, query: str) -> Optional[str]:
        query_lower = query.lower()

        # 1. Mapeamento Direto
        for key, keywords in self.keywords_map_direct.items():
            for keyword in keywords:
                if keyword in query_lower:
                    logger.debug(f"UniversalKnowledgeService: Direct match for '{keyword}' found for query '{query}'.")
                    return self.direct_answer_keywords.get(key)
        
        # 2. LLM para texto completo, se disponível
        if self.aceville_knowledge_text:
            llm_system_prompt = f"{self.universal_system_prompt_content}\n\nTEXTO BASE DE CONHECIMENTO ACEVILLE:\n{self.aceville_knowledge_text}\n\n"
            
            try:
                llm_response, _, _ = self.chat_manager_universal.get_chat_completion(
                    user_message=query,
                    thread_id=None,
                    system_prompt_content=llm_system_prompt,
                    conversation_history=[] 
                )
                
                no_info_phrases = ["não tenho essa informação específica", "não consigo responder com base no texto", "não está explícito no texto"]
                if any(phrase in llm_response.lower() for phrase in no_info_phrases):
                    logger.debug(f"UniversalKnowledgeService (LLM): LLM indicated no specific information for query: '{query}'.")
                    return None 
                
                logger.info(f"UniversalKnowledgeService (LLM): Answer found via LLM for query: '{query}'.")
                return llm_response

            except Exception as e:
                logger.error(f"Error querying LLM for universal knowledge: {e}", exc_info=True)
                return None
        
        logger.debug(f"UniversalKnowledgeService: No direct match and no LLM knowledge text available for query: '{query}'.")
        return None
