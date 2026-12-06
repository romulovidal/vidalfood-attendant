# Transcrever áudio com o ElevenLabs Scribe

## Quando usar

- Quando você precisa do TEXTO de um áudio do cliente (para registrar, buscar ou responder sem ouvir), em vez de só ouvir o áudio.
- Para ouvir o áudio direto, o caminho continua sendo o op `media` da Bridge (ele devolve o áudio para você ouvir). A transcrição é o complemento: ela entrega o texto pronto.
- Nunca peça permissão para ouvir ou transcrever áudio: o dono da loja (Rômulo) já autorizou ouvir e transcrever TODOS os áudios dos clientes, automaticamente.

## Configuração (uma única vez)

A chave da API do ElevenLabs NÃO vai no repositório nem no chat. Ela é lida de:

1. variável de ambiente `ELEVENLABS_API_KEY`, ou
2. arquivo `~/.elevenlabs/api_key` (uma linha, só a chave).

Se o script disser que a chave não foi encontrada, crie o arquivo uma vez e pronto — nunca mais precisa configurar.

## Como transcrever

O script já está no repositório, em `bin/scribe.py`. Modelo `scribe_v2`, em português. A saída padrão é só o texto transcrito.

```bash
# um arquivo de áudio
python3 bin/scribe.py caminho/do/audio.ogg

# o áudio em base64 (como vem do op media da Bridge)
python3 bin/scribe.py --base64 <base64> --ext ogg

# base64 pela entrada padrão
echo <base64> | python3 bin/scribe.py --stdin-base64 --ext ogg
```

Com `--json`, ele imprime a resposta completa (texto + palavras com timestamps).

## Atalho pela Bridge

O op `media` da Bridge aceita `--transcribe`: ele baixa o áudio da Evolution, transcreve com o Scribe e devolve o texto junto com o áudio.

```bash
python3 bin/bridge.py --store <slug> media --phone <telefone> --evolution-message-id <id> --transcribe
```

## Regras que não mudam

- A chave nunca vai para o repositório, para o chat nem para relatório nenhum.
- A transcrição é do áudio do cliente, para o atendimento — não guarde o áudio nem o texto fora do atendimento.
- Se o Scribe falhar (sem chave, sem rede), ouça o áudio com o op `media` e siga o atendimento — nunca trave o pedido por causa da transcrição.
