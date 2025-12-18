import os
import subprocess
import tempfile
from flask import Blueprint, Response, jsonify, request
import requests
import shutil  # Para checar FFmpeg
import boto3  # Novo: Para upload no MinIO (S3-compatible)

principal_bp = Blueprint('principal', __name__)

# Configurações MinIO (use os.environ em produção para segurança)
S3_ENDPOINT = 'minioapichatwoot.operacapital.com.br'
S3_ACCESS_KEY = 's4RDvPYn7RePrDj8Ywps'
S3_SECRET_KEY = 'zOBY8x5kP8CSGaTtCgNIxSsb0n6XF4liM6185P4j'
S3_BUCKET = 'typebot'
S3_REGION = 'us-east-1'
S3_USE_PATH_STYLE = True  # Importante para MinIO

@principal_bp.route('/')
def hello_world():
    return '(NOVO) Olá do assistente OpenAI! 👋'

@principal_bp.route('/convert-mp3-ogg', methods=['POST'])
def convert_from_url():
    try:
        data = request.get_json()
        url = data.get('url')
        filename = data.get('filename')  # Nome base sem extensão

        if not url:
            return jsonify({'error': 'URL do MP3 é obrigatória'}), 400

        # Verificação do FFmpeg
        ffmpeg_path = shutil.which('ffmpeg')
        if not ffmpeg_path:
            return jsonify({'error': 'FFmpeg não encontrado. Instale-o e adicione ao PATH (veja docs: ffmpeg.org). Comandos para teste: ffmpeg -version'}), 500
        print(f'FFmpeg encontrado em: {ffmpeg_path}')

        # Cria arquivo temporário para MP3
        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as temp_input:
            input_path = temp_input.name

        # Baixa o MP3 da URL
        print(f'Baixando MP3 de: {url}')
        response = requests.get(url, stream=True)
        response.raise_for_status()
        with open(input_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        # Checa se o download foi bem-sucedido
        if os.path.getsize(input_path) == 0:
            os.unlink(input_path)
            return jsonify({'error': 'Download falhou: arquivo vazio ou URL inválida'}), 400

        print(f'MP3 baixado: {os.path.getsize(input_path)} bytes')

        # Cria arquivo temporário para OGG
        with tempfile.NamedTemporaryFile(suffix='.ogg', delete=False) as temp_output:
            output_path = temp_output.name

        # Comando FFmpeg: Converte para OGG Opus (compatível com WhatsApp, 64kbps)
        command = [
            ffmpeg_path, '-i', input_path,
            '-c:a', 'libopus', '-b:a', '64k',  # Codec e bitrate para WhatsApp
            '-y', output_path  # Sobrescreve se existir
        ]
        print(f'Executando FFmpeg: {" ".join(command)}')

        # Executa FFmpeg
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0:
            os.unlink(input_path)
            if os.path.exists(output_path):
                os.unlink(output_path)
            print(f'Erro FFmpeg: {result.stderr}')
            return jsonify({'error': f'Falha na conversão: {result.stderr}'}), 500

        # Checa se o OGG foi criado
        if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
            os.unlink(input_path)
            return jsonify({'error': 'Conversão falhou: OGG não gerado'}), 500

        # Lê o OGG
        with open(output_path, 'rb') as f:
            ogg_data = f.read()

        # Limpa arquivos temp
        os.unlink(input_path)
        os.unlink(output_path)

        print(f'OGG convertido: {len(ogg_data)} bytes')

        # Novo: Upload para MinIO (S3-compatible)
        print(f'Upload para MinIO bucket {S3_BUCKET}...')
        s3_client = boto3.client(
            's3',
            endpoint_url=f'https://{S3_ENDPOINT}',
            aws_access_key_id=S3_ACCESS_KEY,
            aws_secret_access_key=S3_SECRET_KEY,
            region_name=S3_REGION,
            # Config para path-style (MinIO)
            config=boto3.session.Config(
                signature_version='s3v4',
                s3={
                    'addressing_style': 'path'  # Para path-style=true
                }
            )
        )

        ogg_key = f"{filename}.ogg"  # Chave no bucket (ex.: test_audio.ogg)
        s3_client.put_object(
            Bucket=S3_BUCKET,
            Key=ogg_key,
            Body=ogg_data,
            ContentType='audio/ogg',
            Metadata={'source': 'converted_from_mp3'}  # Opcional: metadados
        )

        # Gera URL pública do MinIO
        ogg_url = f"https://{S3_ENDPOINT}/{S3_BUCKET}/{ogg_key}"
        print(f'Upload OK! URL: {ogg_url}')

        # Retorna JSON com a URL (em vez de binary)
        return jsonify({
            'success': True,
            'url': ogg_url,
            'filename': ogg_key,
            'size_bytes': len(ogg_data)
        })

    except requests.RequestException as e:
        print(f'Erro no download: {str(e)}')
        if 'input_path' in locals() and os.path.exists(input_path):
            os.unlink(input_path)
        return jsonify({'error': f'Erro ao baixar MP3: {str(e)}'}), 400
    except Exception as e:
        print(f'Erro geral: {str(e)}')
        # Limpa temp se possível
        if 'input_path' in locals() and os.path.exists(input_path):
            os.unlink(input_path)
        if 'output_path' in locals() and os.path.exists(output_path):
            os.unlink(output_path)
        return jsonify({'error': f'Erro ao processar: {str(e)}'}), 500