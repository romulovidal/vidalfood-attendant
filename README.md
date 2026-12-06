# VidalFood Attendant — Muse por loja

Conector do atendente **Vidal**: um Muse por loja atendendo o WhatsApp dos clientes,
falando direto com a Bridge da VidalFood. Sem n8n, sem Gemini, sem intermediário.

Loja piloto: **Dona Fome** (`store_id` `291cf4f8-e793-4bfe-9616-f9389cc4bd6d`, slug `dona-fome`).
Instância Evolution do piloto: `dona-fome-teste`, número `558581584395`.

## Instalar tudo de uma vez

```bash
gh repo clone romulovidal/vidalfood-attendant /tmp/vidalfood-attendant && bash /tmp/vidalfood-attendant/install.sh --yes
```

Isso instala a skill `vidalfood-attendant`, a ferramenta `bridge.py` e o
`worker-prompt.md`. Depois só falta a chave e o arquivo da loja (abaixo),
que nunca vão para o repositório.

## Arquivos

- `bin/bridge.py` — ferramenta de comando da Bridge (só biblioteca padrão do Python).
- `worker-prompt.md` — instruções completas do atendente Vidal. Leia e siga.
- `skills/vidalfood-attendant/` — a skill de atendimento em tempo real
  (`SKILL.md` + `skill.yaml`): o loop de consulta da caixa, a resposta e a resolução
  de problemas. É o que faz o Muse rodar a consulta em tempo real.
- `install.sh` — instala skill, ferramenta e instruções no ambiente do Muse.
- `README.md` — este guia de conexão.

## Configuração (falta só a chave)

Crie estes dois arquivos no seu ambiente:

1. `~/.muse-bridge/bridge-key` — o valor da chave da Bridge, sem quebra de linha.
   Onde pegar: no servidor do Rômulo, no arquivo `/opt/vidalfood/supabase-project/.env`,
   linha `MUSE_BRIDGE_KEY`. No terminal do Coolify:
   `grep '^MUSE_BRIDGE_KEY=' /opt/vidalfood/supabase-project/.env`
   Nunca cole a chave em chat. Guarde-a no arquivo ou no cofre seguro.
2. `~/.muse-bridge/dona-fome.json`:
   `{"store_token": "<o token da query do link do painel>", "store_id": "291cf4f8-e793-4bfe-9616-f9389cc4bd6d", "store_slug": "dona-fome", "bridge_url": "https://api.vidal.food/functions/v1/muse-bridge"}`
   O `store_token` e o `store_id` são os da query do link copiado do painel
   (Gestão > WhatsApp, seção "Vidal (Muse)").

## Como falar com a Bridge

POST para `https://api.vidal.food/functions/v1/muse-bridge`, cabeçalho
`X-Muse-Bridge-Key: <a chave>`, corpo
`{"store_token": "<token>", "op": "<operação>", "params": {...}}`.

Sem o cabeçalho, tudo volta 401. GET na URL volta 405 `method_not_allowed` — é esperado:
**nunca abra o link do painel no navegador**, ele não é uma página, é uma API.
Ou use a ferramenta:

```bash
python3 bin/bridge.py --store dona-fome context --phone <telefone do cliente, só dígitos, com DDI>
python3 bin/bridge.py --store dona-fome inbox --phone <telefone> --limit 10
python3 bin/bridge.py --store dona-fome send --phone <telefone> --text "<resposta>"
```

Operações: `inbox`, `context`, `cart_add`, `cart_remove`, `send_message`, `order_status`,
`product_lookup`, `escalate`, `human_end`, `human_release`, `checkout_start`, `media`.

## O trabalho (o loop)

- A cada ~5 s, chame `inbox`. Se houver mensagem nova, chame `context` para aquele
  telefone e responda seguindo o `worker-prompt.md`. Cada resposta usa o retorno fresco
  da última operação — nada de cache.
- Rede de segurança: a cada ~25 s, procure mensagem parada há mais de 60 s sem resposta.

## Regras que não mudam

- O Muse de uma loja não pode consultar outra. Isolamento total.
- Status de aberto/fechado é o AO VIVO (horário + pausa excepcional + status da loja).
- Pix: código copia-e-cola ISOLADO numa mensagem só. Comprovante em imagem: o Vidal lê
  e confere; se não confirmar, manda para um humano — nunca confirma no escuro.
- Humano vê pela Central da loja; quando o humano encerra, a próxima mensagem volta ao Vidal.
- O conector não aparece para o cliente, só para o admin.

## Se algo não responder

- `401` → falta o cabeçalho `X-Muse-Bridge-Key` ou a chave está errada.
- `403 agent_disabled` → o atendimento está desligado no painel da loja.
- `403 denied` → o token não é dessa loja.
- Mensagem não chega na caixa de entrada → confira o webhook da instância Evolution
  (tem que apontar para `https://api.vidal.food/functions/v1/muse-bridge`) e se a
  instância está conectada ao WhatsApp.

## Atenção — não responder em duplicidade

Se outro observador já estiver atendendo a loja, desligue-o antes de assumir,
ou o cliente recebe duas respostas.
