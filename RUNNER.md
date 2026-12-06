# Vidal Runner — o atendente em tempo real

> **ATENÇÃO — O RUNNER VER A MENSAGEM NÃO É RESPONDER.** O Runner só lê o inbox e imprime a linha; quem responde é VOCÊ, na mesma sessão. Se você parar de responder, as mensagens acumulam sem resposta — e o cliente fica no vácuo. Aconteceu em 06/12: o Runner viu tudo, o marcador andou, mas quem responde parou ~18 min e a Alana ficou 42 min sem resposta. **Regra: responda cada linha na hora, na mesma sessão, sem encerrar. Varredura de segurança a cada 25 s: procure mensagens paradas há mais de 60 s sem resposta e responda. Se perceber que parou, recomece o Runner e responda o acumulado imediatamente.**

O Runner é o loop persistente do atendente: ele fica rodando até o
usuário mandar parar, lendo o inbox da loja a cada 2 segundos e
imprimindo cada mensagem nova como uma linha JSON. O Muse da loja roda
o Runner em segundo plano e responde cada mensagem na MESMA sessão —
quente, sem recomeçar do zero a cada mensagem. É isso que deixa a
resposta rápida (segundos, não ~1 min): sem o loop persistente, cada
mensagem acorda um agente novo do zero, e é esse arranque que custa
~1 min.

## Como ligar

```bash
cd /tmp/vidalfood-attendant   # ou onde o repositório foi instalado
python3 bin/vidal-runner.py --store dona-fome --interval 2
```

Rode em segundo plano (o processo fica vivo enquanto a sessão durar).
Na primeira rodada, sem marcador, ele começa da hora atual — não relê
o histórico. O marcador fica em `~/workspace/.muse-bridge/<slug>.watermark`
e a leitura retoma de onde parou se o Runner reiniciar.

## Como responder (na mesma sessão)

Para cada linha JSON que o Runner imprimir, responda NA MESMA sessão,
sem encerrar:

1. Leia a linha: `phone`, `conversation_id`, `id`, `kind`, `body`, `evolution_message_id`.
2. Se a linha for áudio ou imagem (`kind=audio/image`, corpo vazio), chame `media` com o `evolution_message_id` antes de responder — o áudio volta para você ouvir direto, sem Gemini. Nunca diga que não consegue ouvir áudio. Autorização permanente do dono da loja (Rômulo): você já tem permissão para ouvir TODOS os áudios dos clientes automaticamente, sem pedir permissão a cada áudio — ouça com o `media` e responda; nunca pare esperando permissão para ouvir áudio. Se precisar do TEXTO do áudio, use `media --transcribe` (ElevenLabs Scribe) ou a skill `transcrever-audio`.
2. Chame o `context` para o telefone — COMPLETO só no primeiro contato
   e antes de confirmar o pedido (para conferir disponibilidade e
   preço); no resto, use o ENXUTO (`context --slim`).
3. Componha a resposta seguindo o `worker-prompt.md` e envie com
   `send_message`.
4. Nunca responda duas vezes a mesma mensagem (o `id` da linha é o
   controle) e nunca encerre a sessão por conta própria.

## O Runner não morre por erro de rede

Se a Bridge fechar a conexão sem responder (`RemoteDisconnected`) ou a
rede cair, o Runner registra `runner: inbox HTTP 0: network: ...` no
stderr e tenta de novo no próximo intervalo — ele NÃO morre e o
marcador é preservado, então nenhuma mensagem se perde. Se você vir
muitos `network:` seguidos no log, a Bridge está instável; avise o
Rômulo, mas não reinicie o Runner à toa: ele se recupera sozinho.

## Como desligar

Só quando o usuário mandar. Dois jeitos:

- `Ctrl+C` no processo do Runner; ou
- criar o arquivo `~/workspace/.muse-bridge/<slug>.stop` — o loop
  encerra sozinho na próxima volta.

Para voltar: apagar o `.stop` e rodar o Runner de novo. O marcador é
guardado, então nada é relido e nenhuma mensagem é perdida.
