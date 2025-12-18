import time
import json
from openai import OpenAI, AuthenticationError, APIError, RateLimitError, NotFoundError
from extensions import api_key
from infra.cnpj_ssw import consultar_cnpj_ssw


class CotacaoRegraSSWService:
    
    def __init__(self):
        print("Construtor Integração SSW")
        
    
    def extraiJson(self, jsonn:str) -> dict:
        
        json_start_tag = "```json"
        json_end_tag = "```"
       
      
        start_index = jsonn.find(json_start_tag)
        if start_index == -1:
            raise ValueError("Tag de início JSON '```json' não encontrada.")
       
        json_content_start = start_index + len(json_start_tag) + 1 
        end_index = jsonn.find(json_end_tag, json_content_start)
        if end_index == -1:
            raise ValueError("Tag de fim JSON '```' não encontrada.")
    
        json_string = jsonn[json_content_start:end_index].strip()
    
        json_object = json.loads(json_string)
        
        return json_object 
    
    def process(self, assistant_message_content: str = None) -> dict:
        print("INICIA PROCESSO SSW")
        #consulta_cnpj = consultar_cnpj_ssw("","","")
        print(assistant_message_content)
        if assistant_message_content == None:
            return None
        jsonObj = self.extraiJson(assistant_message_content)
        print("jsonObj: ", jsonObj)
       