#!/usr/bin/env python3
"""Vidal Runner — o loop persistente do atendente da loja.

Fica rodando até o usuário mandar parar: a cada 2 s lê o inbox da loja
com o marcador (watermark) e imprime cada mensagem nova como uma linha
JSON no stdout. O Muse da loja roda este script em segundo plano e
responde cada mensagem na MESMA sessão — quente, sem recomeçar do zero
a cada mensagem — e é isso que deixa a resposta rápida (segundos, não
1 min). Sem o loop persistente, cada mensagem acorda um agente novo do
zero, e é esse arranque que custa ~1 min.

Para parar: Ctrl+C, ou criar o arquivo <slug>.stop em
~/workspace/.muse-bridge/ (o loop encerra sozinho na próxima volta).
Para voltar: apagar o .stop e rodar de novo — o marcador é guardado e
a leitura retoma de onde parou, sem reler o histórico.

Uso:
  python3 bin/vidal-runner.py [--store dona-fome] [--interval 2]

Saída (uma linha JSON por mensagem nova, no stdout):
  {"phone": "...", "conversation_id": "...", "id": "...",
   "kind": "text", "created_at": "...", "body": "...",
   "evolution_message_id": "..."}
O `evolution_message_id` é o que permite ouvir um áudio novo (ou ler
uma imagem): o Muse chama `media` com ele antes de responder.
Erros e estado vão para o stderr, nunca para o stdout. Só stdlib.
"""

import argparse
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bridge  # noqa: E402  (mesma pasta: config, chave e URL da Bridge)


def log(msg):
    sys.stderr.write("runner: %s\n" % msg)
    sys.stderr.flush()


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def read_watermark(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            value = fh.read().strip()
        if value:
            return value
    except OSError:
        pass
    return ""


def write_watermark(path, value):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(value + "\n")


def post_inbox(cfg, bridge_key, since, limit=50):
    """Chama o op inbox sem sair do processo em erro de rede (o loop
    precisa sobreviver a uma falha transitória e tentar de novo)."""
    url = cfg.get("bridge_url") or bridge.DEFAULT_BRIDGE_URL
    body = {"store_token": cfg["store_token"], "op": "inbox",
            "params": {"since": since, "limit": limit}}
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json",
                 "X-Muse-Bridge-Key": bridge_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=bridge.TIMEOUT_S) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")
    except (urllib.error.URLError, http.client.HTTPException,
            ConnectionError, OSError) as exc:
        # RemoteDisconnected (a Bridge fechou a conexão sem responder) cai
        # aqui — e NÃO pode matar o Runner. Devolve status 0 e o loop
        # registra e tenta de novo no próximo intervalo, sem perder o
        # marcador e sem reler nada.
        return 0, "network: %s" % exc


def main():
    parser = argparse.ArgumentParser(
        prog="vidal-runner.py",
        description="Loop persistente do atendente: lê o inbox a cada "
                    "intervalo e imprime cada mensagem nova como JSON.",
    )
    parser.add_argument("--store", default=bridge.DEFAULT_SLUG,
                        help="slug da loja (padrão: dona-fome)")
    parser.add_argument("--interval", type=float, default=2,
                        help="segundos entre as leituras (padrão: 2)")
    args = parser.parse_args()

    cfg = bridge.load_config(args.store)
    bridge_key = bridge.load_bridge_key()
    watermark_path = os.path.join(bridge.BRIDGE_DIR, args.store + ".watermark")
    stop_path = os.path.join(bridge.BRIDGE_DIR, args.store + ".stop")

    watermark = read_watermark(watermark_path)
    if not watermark:
        # Primeira rodada: começa da hora atual para não reler o histórico.
        watermark = now_iso()
        write_watermark(watermark_path, watermark)
        log("sem marcador — começando de %s" % watermark)
    log("loja %s — lendo o inbox a cada %ss (marcador %s)"
        % (args.store, args.interval, watermark))

    try:
        while True:
            try:
                if os.path.exists(stop_path):
                    log("arquivo .stop encontrado — encerrando.")
                    return 0
                status, raw = post_inbox(cfg, bridge_key, watermark)
                if status == 200:
                    try:
                        payload = json.loads(raw)
                    except (json.JSONDecodeError, TypeError):
                        payload = None
                    if isinstance(payload, dict) and payload.get("ok"):
                        newest = watermark
                        for msg in payload.get("messages", []):
                            line = {
                                "phone": msg.get("phone"),
                                "conversation_id": msg.get("conversation_id"),
                                "id": msg.get("id"),
                                "kind": msg.get("kind"),
                                "created_at": msg.get("created_at"),
                                "body": msg.get("body") or "",
                                "evolution_message_id": msg.get("evolution_message_id"),
                            }
                            print(json.dumps(line, ensure_ascii=False), flush=True)
                            created = str(msg.get("created_at") or "")
                            if created > newest:
                                newest = created
                        if newest != watermark:
                            watermark = newest
                            write_watermark(watermark_path, watermark)
                    else:
                        log("inbox devolveu erro: %s" % (raw[:200],))
                else:
                    log("inbox HTTP %s: %s" % (status, raw[:200]))
            except Exception as exc:
                # Erro inesperado numa volta NÃO pode matar o Runner:
                # registra, espera o intervalo e tenta de novo. O marcador
                # é preservado, então nenhuma mensagem se perde.
                log("erro na volta (seguindo): %r" % (exc,))
            time.sleep(args.interval)
    except KeyboardInterrupt:
        log("interrompido (Ctrl+C) — encerrando.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
