import sys
import requests
import json

# --- Configuração do Módulo Validador ---
# O módulo 'validador' não é um módulo Python padrão.
# Se você tiver um arquivo 'validador.py' com as funções 'valida_cnpj' e 'valida_cpf',
# certifique-se de que ele esteja no mesmo diretório ou no PYTHONPATH.
# Para fins de demonstração, se o módulo não for encontrado, usaremos um mock simples.
try:
    import validador
except ImportError:
    print("Aviso: Módulo 'validador' não encontrado. Usando funções mock para validação.")
    class MockValidator:
        def valida_cnpj(self, cnpj):
            # Validação mock: um CNPJ válido teria 14 dígitos.
            return len(cnpj) == 14 and cnpj.isdigit()
        def valida_cpf(self, cpf):
            # Validação mock: um CPF válido teria 11 dígitos.
            return len(cpf) == 11 and cpf.isdigit()
    validador = MockValidator()
# ----------------------------------------

def consultar_cnpj_ssw(cnpj_remetente_input: str, cnpj_destinatario_input: str, tipo_consulta_input: str) -> dict:
    """
    Realiza a consulta de CNPJ/CPF de remetente e destinatário na API da SSW.

    Args:
        cnpj_remetente_input (str): O CNPJ ou CPF do remetente (pode conter caracteres não numéricos).
        cnpj_destinatario_input (str): O CNPJ ou CPF do destinatário (pode conter caracteres não numéricos).
        tipo_consulta_input (str): O tipo de consulta (ex: "cliente", "fornecedor", etc.).
                                   Este parâmetro é passado, mas não é usado na lógica atual de
                                   chamada da API SSW neste script.

    Returns:
        dict: Um dicionário contendo os resultados da consulta no formato esperado pelo script original.
              Ex: {"variavelLista": [{"nome": "cnpj_remetente_pesquisa", "valor": "OK"}, ...]}
    """
    # Limpeza dos CNPJs/CPFs
    cnpjRemetente = "".join(char for char in cnpj_remetente_input if char.isdigit())
    tipoRemetente = "CNPJ"
    if len(cnpjRemetente) == 11:
        tipoRemetente = "CPF"

    cnpjDestinatario = "".join(char for char in cnpj_destinatario_input if char.isdigit())
    tipoDestinatario = "CNPJ"
    if len(cnpjDestinatario) == 11:
        tipoDestinatario = "CPF"

    tipo = tipo_consulta_input.lower() # Este 'tipo' é processado mas não utilizado nas chamadas de API abaixo.

    # Validação dos CNPJs/CPFs
    validarCnpjCpfRemetente = False
    if validador.valida_cnpj(cnpjRemetente) or validador.valida_cpf(cnpjRemetente):
       validarCnpjCpfRemetente = True

    validarCnpjCpfDestinatario = False
    if validador.valida_cnpj(cnpjDestinatario) or validador.valida_cpf(cnpjDestinatario):
       validarCnpjCpfDestinatario = True

    # --- Obtenção do Token ---
    urlToken = "https://ssw.inf.br/api/generateToken"
    headersToken = {
       'Content-Type': 'application/json',
    }
    bodyToken = {
        "domain": "ACV",
        "username": "bot01",
        "password": "01bot01",
        "cnpj_edi": "81560047000101"
    }     

    token = None
    try:
        responseToken = requests.post(url=urlToken, data=json.dumps(bodyToken), headers=headersToken, timeout=10)
        responseToken.raise_for_status() # Lança um HTTPError para respostas 4xx/5xx
        apiToken = responseToken.json()
        token = apiToken.get('token')
        if not token:
            return {"variavelLista": [{"nome": "error", "valor": "Token não recebido da API de autenticação."}]}
    except requests.exceptions.RequestException as e:
        return {"variavelLista": [{"nome": "error", "valor": f"Erro ao obter token da API: {e}"}]}
    
    # --- Processamento dos Clientes (Remetente e Destinatário) ---
    VariavelLista = []
    
    # REMETENTE
    valor_remetente = "OK"
    mensagem_remetente = ""
    localidade_remetente = ""
    if validarCnpjCpfRemetente:     
        url_remetente = f"https://ssw.inf.br/api/consultaGenerica/consultaClientes?idCliente={cnpjRemetente}"
        headers_consulta = {
            'Content-Type': 'application/json',
            'Authorization': token
        }
        try:
            response_remetente = requests.get(url_remetente, headers=headers_consulta, timeout=10)
            response_remetente.raise_for_status()
            cliente_remetente = response_remetente.json()

            if cliente_remetente.get('erro'): # Verifica se a chave 'erro' existe e é True
                valor_remetente = "ERRO"
                mensagem_remetente = cliente_remetente.get('mensagem', "Erro desconhecido na consulta do remetente.")
                localidade_remetente = ""
            else:
                localidade_remetente = f"{cliente_remetente.get('uf', '')}|{cliente_remetente.get('cidade', '')}"
        except requests.exceptions.RequestException as e:
            valor_remetente = "ERRO"
            mensagem_remetente = f"Erro na consulta do remetente: {e}"
            localidade_remetente = ""
    else:
        valor_remetente = "FALHA"
        mensagem_remetente = "CNPJ/CPF Remetente não é válido!"

    VariavelLista.append({"nome": "cnpj_remetente_pesquisa", "valor": valor_remetente})
    VariavelLista.append({"nome": "localidade_remetente", "valor": localidade_remetente})
    VariavelLista.append({"nome": "tipo_remetente", "valor": tipoRemetente})

    # DESTINATARIO
    valor_destinatario = "OK"
    mensagem_destinatario = ""
    localidade_destinatario = ""
    # Corrigido: Usar 'validarCnpjCpfDestinatario' para o destinatário
    if validarCnpjCpfDestinatario:     
        url_destinatario = f"https://ssw.inf.br/api/consultaGenerica/consultaClientes?idCliente={cnpjDestinatario}"
        headers_consulta = {
            'Content-Type': 'application/json',
            'Authorization': token
        }
        try:
            response_destinatario = requests.get(url_destinatario, headers=headers_consulta, timeout=10)
            response_destinatario.raise_for_status()
            cliente_destinatario = response_destinatario.json()
            
            if cliente_destinatario.get('erro'): # Verifica se a chave 'erro' existe e é True
                valor_destinatario = "ERRO"
                mensagem_destinatario = cliente_destinatario.get('mensagem', "Erro desconhecido na consulta do destinatário.")
                localidade_destinatario = ""
            else:
                localidade_destinatario = f"{cliente_destinatario.get('uf', '')}|{cliente_destinatario.get('cidade', '')}"
        except requests.exceptions.RequestException as e:
            valor_destinatario = "ERRO"
            mensagem_destinatario = f"Erro na consulta do destinatário: {e}"
            localidade_destinatario = ""
    else:
        valor_destinatario = "FALHA"
        mensagem_destinatario = "CNPJ/CPF Destinatário não é válido!"

    VariavelLista.append({"nome": "cnpj_destinatario_pesquisa", "valor": valor_destinatario})
    VariavelLista.append({"nome": "localidade_destinatario", "valor": localidade_destinatario})
    VariavelLista.append({"nome": "tipo_destinatario", "valor": tipoDestinatario})

    # Combina mensagens de erro se houver.
    final_mensagem_ssw = ""
    if mensagem_remetente and mensagem_destinatario:
        final_mensagem_ssw = f"Remetente: {mensagem_remetente}; Destinatário: {mensagem_destinatario}"
    elif mensagem_remetente:
        final_mensagem_ssw = mensagem_remetente
    elif mensagem_destinatario:
        final_mensagem_ssw = mensagem_destinatario

    VariavelLista.append({"nome": "cnpj_mensagem_ssw", "valor": final_mensagem_ssw})

    obj = {"variavelLista": VariavelLista}
    return obj

# --- Exemplo de Uso ---
"""
if __name__ == "__main__":
    # Este bloco permite que o script seja executado como um programa independente (como antes)
    # ou testado com valores fixos.

    if len(sys.argv) > 1:
        # Execução via linha de comando (mantém compatibilidade com o uso original)
        arg_string = sys.argv[1]
        parametros_split = arg_string.split(";")
        
        if len(parametros_split) == 3:
            cnpj_remetente_cli = parametros_split[0]
            cnpj_destinatario_cli = parametros_split[1]
            tipo_cli = parametros_split[2]
            
            print(f"Executando via linha de comando com: Remetente={cnpj_remetente_cli}, Destinatário={cnpj_destinatario_cli}, Tipo={tipo_cli}")
            result = consultar_cnpj_ssw(cnpj_remetente_cli, cnpj_destinatario_cli, tipo_cli)
            # Imprime o resultado formatado em JSON
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("Erro: O argumento deve ter o formato 'CNPJ_REMETENTE;CNPJ_DESTINATARIO;TIPO'.")
            print("Exemplo: python seu_script.py '11.222.333/0001-44;55.666.777/0001-88;CLIENTE'")
    else:
        # Execução de exemplo quando chamado diretamente (útil para testes ou integração)
        print("Nenhum argumento fornecido via linha de comando.")
        print("Executando com valores de exemplo para demonstração de como chamar a função.")
        
        # Substitua com CNPJs/CPFs reais para testar a API com dados válidos.
        # Use um CNPJ válido para 'remetente' e outro para 'destinatario' para ver o fluxo completo.
        cnpj_remetente_exemplo = "81560047000101"  # Exemplo de CNPJ (SSW EDI)
        cnpj_destinatario_exemplo = "33333333000133" # Exemplo de CNPJ (altere para um válido)
        tipo_exemplo = "CLIENTE" # 'tipo' não é usado na lógica atual, mas é esperado pela função.

        print(f"\nChamando consultar_cnpj_ssw('{cnpj_remetente_exemplo}', '{cnpj_destinatario_exemplo}', '{tipo_exemplo}')")
        
        # Chamada da função
        resultado_consulta = consultar_cnpj_ssw(cnpj_remetente_exemplo, cnpj_destinatario_exemplo, tipo_exemplo)
        
        # Imprime o resultado no formato JSON
        print("\nResultado da consulta (exemplo de chamada via código):")
        print(json.dumps(resultado_consulta, ensure_ascii=False, indent=2))
        
        print("\nPara usar a validação real de CNPJ/CPF, certifique-se de ter o módulo 'validador.py'")
        print("disponível no seu ambiente de execução.")
"""