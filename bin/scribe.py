#!/usr/bin/env python3
"""Transcreve um áudio com o ElevenLabs Scribe (speech-to-text).

Uso:
  python3 bin/scribe.py <arquivo.ogg|mp3|wav|m4a> [--json]
  python3 bin/scribe.py --base64 <base64-do-audio> [--ext ogg] [--json]
  echo <base64> | python3 bin/scribe.py --stdin-base64 [--ext ogg] [--json]

A chave da API do ElevenLabs NÃO vai no repositório nem no chat. Ela é lida de:
  1. variável de ambiente ELEVENLABS_API_KEY, ou
  2. arquivo ~/.elevenlabs/api_key (uma linha, só a chave).

O modelo é o scribe_v2, em português. A saída padrão é só o texto transcrito.
Com --json, imprime a resposta completa (texto + palavras com timestamps).
"""
import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
import uuid

API_URL = "https://api.elevenlabs.io/v1/speech-to-text"
MODEL_ID = "scribe_v2"
LANGUAGE_CODE = "pt"

EXT_TO_MIMETYPE = {
    "ogg": "audio/ogg",
    "oga": "audio/ogg",
    "mp3": "audio/mpeg",
    "wav": "audio/wav",
    "m4a": "audio/mp4",
    "webm": "audio/webm",
    "flac": "audio/flac",
}


def read_api_key():
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if key:
        return key
    key_file = os.path.expanduser("~/.elevenlabs/api_key")
    try:
        with open(key_file, "r", encoding="utf-8") as fh:
            key = fh.read().strip()
    except OSError:
        key = ""
    if not key:
        sys.stderr.write(
            "ERRO: chave da API do ElevenLabs não encontrada.\n"
            "Coloque-a em ~/.elevenlabs/api_key (uma linha, só a chave) "
            "ou na variável ELEVENLABS_API_KEY.\n"
            "A chave nunca vai para o repositório nem para o chat.\n"
        )
        sys.exit(2)
    return key


def transcribe(audio_bytes, mimetype, api_key):
    boundary = "----" + uuid.uuid4().hex

    def part(name, value, filename=None, ctype=None):
        header = f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"'
        if filename:
            header += f'; filename="{filename}"'
        header += "\r\n"
        if ctype:
            header += f"Content-Type: {ctype}\r\n"
        header += "\r\n"
        body = value if isinstance(value, bytes) else value.encode("utf-8")
        return header.encode("utf-8") + body + b"\r\n"

    body = b""
    body += part("model_id", MODEL_ID)
    body += part("language_code", LANGUAGE_CODE)
    body += part("file", audio_bytes, filename="audio", ctype=mimetype)
    body += f"--{boundary}--\r\n".encode("utf-8")

    req = urllib.request.Request(API_URL, data=body, method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    req.add_header("xi-api-key", api_key)
    opener = urllib.request.build_opener()
    try:
        with opener.open(req, timeout=180) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        sys.stderr.write(f"ERRO: ElevenLabs devolveu HTTP {exc.code}: {detail}\n")
        sys.exit(1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", help="arquivo de áudio a transcrever")
    parser.add_argument("--base64", dest="b64", help="áudio em base64 (ex.: o retorno do op media da Bridge)")
    parser.add_argument("--stdin-base64", action="store_true", help="lê o áudio em base64 da entrada padrão")
    parser.add_argument("--ext", default="ogg", help="extensão do áudio quando vier em base64 (padrão: ogg)")
    parser.add_argument("--json", action="store_true", help="imprime a resposta completa em JSON")
    args = parser.parse_args(argv)

    if args.file:
        ext = os.path.splitext(args.file)[1].lstrip(".").lower() or "ogg"
        try:
            with open(args.file, "rb") as fh:
                audio_bytes = fh.read()
        except OSError as exc:
            sys.stderr.write(f"ERRO: não consegui ler o arquivo: {exc}\n")
            sys.exit(2)
    elif args.b64:
        try:
            audio_bytes = base64.b64decode(args.b64)
        except Exception as exc:
            sys.stderr.write(f"ERRO: base64 inválido: {exc}\n")
            sys.exit(2)
        ext = args.ext.lower()
    elif args.stdin_base64:
        try:
            audio_bytes = base64.b64decode(sys.stdin.read().strip())
        except Exception as exc:
            sys.stderr.write(f"ERRO: base64 inválido: {exc}\n")
            sys.exit(2)
        ext = args.ext.lower()
    else:
        parser.print_usage(sys.stderr)
        sys.stderr.write("ERRO: informe um arquivo, --base64 ou --stdin-base64.\n")
        sys.exit(2)

    mimetype = EXT_TO_MIMETYPE.get(ext, "audio/ogg")
    api_key = read_api_key()
    result = transcribe(audio_bytes, mimetype, api_key)
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(result.get("text", ""))


if __name__ == "__main__":
    main()
