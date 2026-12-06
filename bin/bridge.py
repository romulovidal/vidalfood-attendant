#!/usr/bin/env python3
"""CLI do conector VidalFood Attendant ("Muse por loja").

Fala com a Muse Bridge direta (edge function) em nome de UMA loja. O token da loja
é a identidade: a Bridge resolve a loja a partir dele e nunca devolve dado
de outra loja. Não existe flag --store-id nesta CLI, por construção.

Config por loja: ~/workspace/.muse-bridge/<slug>.json
    {"store_token": "...", "store_id": "...", "store_slug": "...",
     "bridge_url": "https://api.vidal.food/functions/v1/muse-bridge"}

Chave da Bridge: ~/workspace/.muse-bridge/bridge-key (header X-Muse-Bridge-Key).

Segredos nunca são impressos. Logs mostram no máximo os 4 últimos
caracteres do token. Só stdlib (urllib).
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

HOME = os.path.expanduser("~")
BRIDGE_DIR = os.path.join(HOME, "workspace", ".muse-bridge")
DEFAULT_BRIDGE_URL = "https://api.vidal.food/functions/v1/muse-bridge"
DEFAULT_SLUG = "dona-fome"
TIMEOUT_S = 30

# op da Bridge -> nome do subcomando da CLI
OPS = {
    "inbox": "inbox",
    "context": "context",
    "cart_add": "cart-add",
    "cart_remove": "cart-remove",
    "send_message": "send",
    "order_status": "order-status",
    "product_lookup": "product-lookup",
    "escalate": "escalate",
    "human_end": "human-end",
    "human_release": "human-release",
    "checkout_start": "checkout-start",
    "media": "media",
}
CMD_TO_OP = {v: k for k, v in OPS.items()}


def mask(secret):
    """Mostra só os 4 últimos caracteres de um segredo, para logs."""
    if not secret:
        return "<vazio>"
    s = str(secret)
    return "***" + s[-4:] if len(s) > 4 else "****"


def load_config(slug):
    path = os.path.join(BRIDGE_DIR, slug + ".json")
    if not os.path.exists(path):
        sys.stderr.write(
            "ERRO: config da loja não encontrada: %s\n"
            "O token desta loja ainda não foi gerado.\n"
            "A migration cria o token (store_agent_settings.api_token) e o "
            "agente principal preenche esta config depois dela.\n"
            "Sem o token não há como falar com a Bridge.\n" % path
        )
        sys.exit(2)
    with open(path, "r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    for field in ("store_token", "store_id", "store_slug"):
        if not cfg.get(field):
            sys.stderr.write(
                "ERRO: config %s incompleta: falta o campo %r.\n" % (path, field)
            )
            sys.exit(2)
    return cfg


def load_bridge_key():
    path = os.path.join(BRIDGE_DIR, "bridge-key")
    if not os.path.exists(path):
        sys.stderr.write(
            "ERRO: chave da Bridge não encontrada: %s\n" % path
        )
        sys.exit(2)
    with open(path, "r", encoding="utf-8") as fh:
        key = fh.read().strip()
    if not key:
        sys.stderr.write("ERRO: chave da Bridge vazia: %s\n" % path)
        sys.exit(2)
    return key


def call_bridge(cfg, bridge_key, op, params, verbose=False):
    url = cfg.get("bridge_url") or DEFAULT_BRIDGE_URL
    body = {"store_token": cfg["store_token"], "op": op, "params": params}
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "X-Muse-Bridge-Key": bridge_key,
        },
        method="POST",
    )
    if verbose:
        sys.stderr.write(
            "bridge: POST %s op=%s store=%s token=%s\n"
            % (url, op, cfg.get("store_slug"), mask(cfg["store_token"]))
        )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return resp.status, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        return exc.code, raw
    except urllib.error.URLError as exc:
        sys.stderr.write("ERRO: não foi possível alcançar a Bridge: %s\n" % exc)
        sys.exit(1)


def build_params(args):
    """Monta params a partir das flags. --json aceita params brutos."""
    params = {}
    if getattr(args, "json_params", None):
        try:
            params = json.loads(args.json_params)
        except json.JSONDecodeError as exc:
            sys.stderr.write("ERRO: --json inválido: %s\n" % exc)
            sys.exit(2)
        if not isinstance(params, dict):
            sys.stderr.write("ERRO: --json precisa ser um objeto JSON.\n")
            sys.exit(2)
    # O isolamento é por construção: a CLI nunca envia store_id.
    # Quem tenta forçar outro store_id pelo --json é barrado aqui.
    if "store_id" in params or "store_slug" in params:
        sys.stderr.write(
            "ERRO: params com store_id/store_slug são recusados.\n"
            "O token é a identidade da loja; a Bridge resolve a loja "
            "a partir dele. Não existe como pedir dados de outra loja.\n"
        )
        sys.exit(2)
    for flag, key in (
        ("phone", "phone"),
        ("product", "product_name"),
        ("quantity", "quantity"),
        ("variant", "variant_name"),
        ("modifiers", "modifiers"),
        ("note", "note"),
        ("answer", "answer"),
        ("text", "text"),
        ("order_id", "order_id"),
        ("term", "term"),
        ("reason", "reason"),
        ("media_url", "media_url"),
        ("media_type", "media_type"),
        ("evolution_message_id", "evolution_message_id"),
        ("limit", "limit"),
        ("since", "since"),
        ("payment", "payment_method"),
        ("mode", "mode"),
        ("address_street", "address_street"),
        ("address_number", "address_number"),
        ("address_cep", "address_cep"),
        ("address_index", "address_index"),
        ("address_complement", "address_complement"),
        ("slim", "slim"),
    ):
        value = getattr(args, flag, None)
        if value is not None:
            params[key] = value
    return params


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="bridge.py",
        description=(
            "CLI do Vidal (Muse por loja): fala com a Muse Bridge em nome "
            "de uma loja VidalFood. O token da config é a identidade da "
            "loja; não existe flag --store-id."
        ),
    )
    parser.add_argument(
        "--store", default=DEFAULT_SLUG,
        help="slug da loja (padrão: dona-fome). Lê "
             "~/.muse-bridge/<slug>.json",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="mostra a chamada na stderr (token mascarado)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(sp):
        sp.add_argument("--phone", help="telefone do cliente (só dígitos, com DDI)")
        sp.add_argument("--json", dest="json_params",
                        help="params brutos em JSON (nunca com store_id)")

    p = sub.add_parser("inbox", help="mensagens novas desde a última leitura")
    add_common(p)
    p.add_argument("--limit", type=int, help="máximo de mensagens")
    p.add_argument("--since", help="só mensagens após este id/timestamp")

    p = sub.add_parser("context", help="contexto vivo de uma conversa (loja, cardápio, carrinho, cliente, pedidos, histórico, horário)")
    add_common(p)
    p.add_argument("--slim", action="store_true", help="contexto enxuto: sem cardápio e sem histórico — só o que mudou (carrinho, estado, pedidos)")

    p = sub.add_parser("cart-add", help="adiciona um item ao carrinho (revalida ao vivo; devolve o carrinho fresco)")
    add_common(p)
    p.add_argument("--product", required=True, help="nome exato do item no cardápio")
    p.add_argument("--quantity", type=int, default=1, help="quantidade (padrão: 1)")
    p.add_argument("--variant", help="variante escolhida pelo cliente (ex.: Arroz)")
    p.add_argument("--modifiers", help="adicionais separados por vírgula (ex.: Farofa, Salada)")
    p.add_argument("--note", help="observação livre do cliente (ex.: sem cebola)")
    p.add_argument("--answer", help="resposta à pergunta de montagem pendente")

    p = sub.add_parser("cart-remove", help="tira um item do carrinho")
    add_common(p)
    p.add_argument("--product", required=True, help="nome do item ou número da lista do carrinho")

    p = sub.add_parser("send", help="envia uma mensagem de texto ao cliente")
    add_common(p)
    p.add_argument("--text", required=True, help="texto a enviar")

    p = sub.add_parser("order-status", help="status ao vivo dos pedidos do cliente")
    add_common(p)
    p.add_argument("--order-id", help="id do pedido (opcional; sem ele, lista os em andamento)")

    p = sub.add_parser("product-lookup", help="busca um item no cardápio vivo por nome/descrição/categoria")
    add_common(p)
    p.add_argument("--term", required=True, help="termo da busca")

    p = sub.add_parser("escalate", help="passa a conversa para o humano na Central da loja")
    add_common(p)
    p.add_argument("--reason", help="motivo da escalada")

    p = sub.add_parser("human-end", help="encerra o atendimento humano: a próxima mensagem do cliente abre uma conversa nova com o Vidal")
    add_common(p)

    p = sub.add_parser("human-release", help="o humano devolve a conversa ao Vidal na mesma conversa (restaura o estado anterior)")
    add_common(p)

    p = sub.add_parser("checkout-start", help="inicia o checkout com a modalidade e o pagamento escolhidos")
    add_common(p)
    p.add_argument("--mode", help="entrega ou retirada")
    p.add_argument("--payment", help="pix, cartao, dinheiro ou pix_manual")
    p.add_argument("--address-street", help="rua do endereço novo (a Bridge autocompleta o CEP)")
    p.add_argument("--address-number", help="número do endereço novo")
    p.add_argument("--address-cep", help="CEP do endereço novo (quando o cliente mandar o CEP)")
    p.add_argument("--address-index", type=int, help="número do endereço salvo na lista (1 = padrão)")
    p.add_argument("--address-complement", help="complemento do endereço novo")

    p = sub.add_parser("media", help="baixa/transcreve uma mídia recebida (áudio ou imagem de comprovante)")
    add_common(p)
    p.add_argument("--evolution-message-id", help="id da mensagem na Evolution (o jeito certo de ouvir um áudio novo)")
    p.add_argument("--media-url", help="url da mídia na Evolution")
    p.add_argument("--media-type", help="audio ou image")
    p.add_argument("--transcribe", action="store_true", help="transcreve o áudio com o ElevenLabs Scribe e devolve o texto junto")

    args = parser.parse_args(argv)
    cfg = load_config(args.store)
    bridge_key = load_bridge_key()
    op = CMD_TO_OP[args.command]
    params = build_params(args)
    status, raw = call_bridge(cfg, bridge_key, op, params, verbose=args.verbose)
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        parsed = None
    if parsed is not None and op == "media" and getattr(args, "transcribe", False):
        # Transcreve o áudio baixado com o Scribe e devolve o texto junto.
        # Se a transcrição falhar, o áudio continua valendo — nunca trava o atendimento.
        b64 = parsed.get("base64") if isinstance(parsed, dict) else None
        mime = parsed.get("mime", "") if isinstance(parsed, dict) else ""
        if b64:
            ext = "ogg"
            if "mpeg" in mime or "mp3" in mime:
                ext = "mp3"
            elif "wav" in mime:
                ext = "wav"
            elif "mp4" in mime or "m4a" in mime:
                ext = "m4a"
            scribe = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scribe.py")
            try:
                proc = subprocess.run(
                    [sys.executable, scribe, "--base64", b64, "--ext", ext],
                    capture_output=True, text=True, timeout=180,
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    parsed["transcription"] = proc.stdout.strip()
                else:
                    parsed["transcription_error"] = (proc.stderr or "scribe sem saída").strip()[:300]
            except Exception as exc:
                parsed["transcription_error"] = str(exc)[:300]
    if parsed is not None:
        print(json.dumps(parsed, ensure_ascii=False, indent=2))
    else:
        print(raw)
    if status != 200:
        sys.stderr.write("Bridge respondeu HTTP %s para op=%s\n" % (status, op))
        sys.exit(1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
