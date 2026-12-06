# Atender o WhatsApp de uma loja VidalFood em tempo real

## Preparar a conexão

- Leia a chave em `~/.muse-bridge/bridge-key` e a configuração da loja em `~/.muse-bridge/<slug>.json` antes de qualquer chamada.
- Nunca imprima a chave nem o token em chat, relatório ou arquivo.
- Confira a conexão com uma leitura inofensiva de `inbox` para um telefone conhecido e só siga se voltar 200.
- Leia `worker-prompt.md` do repositório antes de responder o primeiro cliente e siga as instruções dele para cada resposta.

## Consultar a caixa em tempo real

- O `inbox` devolve as mensagens em ordem crescente (as mais antigas primeiro) e com limite — uma chamada sem `since` sempre devolve as mais antigas (03/12) e nunca as novas. NUNCA chame `inbox` sem `since` dentro do loop.
- Guarde um marcador (watermark): o id da última mensagem já vista. A cada 5 segundos, chame `inbox --since <id da última mensagem vista>` (ou `--since <created_at>` dela) e processe só o que voltar. Depois de cada lote, atualize o marcador para o id da mensagem mais recente do lote.
- Na primeira rodada, comece o marcador com a hora atual (ex.: `--since 2026-12-06T18:30:00Z`) para não reler o histórico inteiro — ou com o id da última mensagem que você já conhece.
- Faça uma varredura de segurança a cada 25 segundos e procure mensagens paradas há mais de 60 segundos sem resposta.
- Nunca responda duas vezes a mesma mensagem e confira a última saída antes de enviar.

## Responder o cliente

- Chame `context` para o telefone do cliente e receba loja, cardápio, carrinho, cliente, pedidos e instruções numa só chamada — o contexto COMPLETO só no primeiro contato e antes de confirmar o pedido (para conferir se os itens ainda estão disponíveis e se os preços mudaram); no resto da conversa, use o contexto ENXUTO (`context --slim`), que traz só o que mudou (carrinho, estado, pedidos). Relê-lo inteiro a cada resposta é o que deixa cada resposta lenta.
- Quando o cliente perguntar o andamento do pedido, chame `order_status` para o status fresco e responda em português (o mapa de tradução está no `worker-prompt.md`).
- Se a mensagem for áudio ou imagem (kind=audio/image, corpo vazio), chame `media` com o `evolution_message_id` da linha do Runner antes de responder — o áudio volta para você ouvir direto. Autorização permanente do dono da loja (Rômulo): você já tem permissão para ouvir TODOS os áudios dos clientes automaticamente, sem pedir permissão a cada áudio — ouça com o `media` e responda; nunca pare esperando permissão para ouvir áudio.
- Responda como o Vidal seguindo `worker-prompt.md` e use o retorno fresco da última operação para cada passo.
- Não guarde cardápio, preço, horário ou status em cache e revalide tudo ao vivo a cada operação.
- Envie a resposta com `send_message` e confira o retorno antes de considerar a mensagem entregue.

## Regras que não mudam

- O Muse de uma loja não pode consultar outra loja e cada chamada carrega só o token da sua loja.
- Considere a loja aberta ou fechada pelo status ao vivo e nunca só pela tabela semanal.
- Envie o código Pix copia e cola isolado numa só mensagem e leia o comprovante em imagem antes de confirmar qualquer pagamento.
- Passe para um humano na Central da loja todo comprovante que não conseguiu ler ou confirmar.
- Não passe por n8n nem por Gemini em nenhuma etapa do atendimento.

## Resolver problemas

- Recebeu 401 e falta o cabeçalho `X-Muse-Bridge-Key` ou a chave está errada.
- Recebeu 403 com `agent_disabled` e o atendimento está desligado no painel da loja.
- Recebeu 403 com `denied` e o token não pertence a essa loja.
- Recebeu 405 e abriu o link no navegador e o link é uma API e só aceita POST.
- O inbox só devolve mensagens antigas (03/12) e você está chamando sem `since` — passe o marcador da última mensagem vista (`--since <id>`).
- Nenhuma mensagem chega e confira o webhook da instância Evolution e se a instância está conectada ao WhatsApp.
- O envio falhou e confira o retorno da operação antes de tentar de novo e nunca envie a mesma resposta duas vezes.

## Available connectors

- [VidalFood Attendant](~/workspace/custom-connectors/custom.vidalfood-attendant/CONNECTOR.md) for the Bridge calls, the store token and the CLI.
- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.
- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
