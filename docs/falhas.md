# Recuperação do consumidor

**Execução neste ambiente: pendente.** Docker, PostgreSQL e RabbitMQ não estão
disponíveis. Os passos abaixo são um roteiro, não evidência de teste executado.

## Continuidade e recuperação

Com Docker instalado, na raiz do projeto:

```sh
docker compose up --build -d --wait
python -m scripts.failure
```

O script exige dois assentos livres, para o consumidor pelo terminal, faz duas
reservas HTTP reais, verifica comprovantes pendentes, reinicia o consumidor e
aguarda emissão. Confere ausência de duplicatas e preserva o resultado em
`artifacts/local/falha/result.json` e os logs em `containers.log`.
Execute sem outros usuários reservando ao mesmo tempo para manter as
contagens de controle. O script não limpa dados e ocupa os dois assentos.

Para demonstrar manualmente pela página:

1. Execute `docker compose stop consumer` no terminal.
2. Reserve dois assentos livres em http://localhost:5000.
3. Mostre a reserva confirmada e os comprovantes pendentes na área 02.
4. Execute `docker compose start consumer`.
5. Aguarde a atualização periódica mostrar os comprovantes emitidos.
6. Execute `docker compose exec -T api python -m scripts.audit`.
7. Confira `duplicate_seats=0`, `duplicate_receipts=0`, `pending_receipts=0`
   e `pending_events=0` após o processamento de todas as mensagens.

Os logs reais devem conter `reserva_confirmada`, `outbox_publicada`,
`comprovante_salvo` e `ack_enviado`, com identificadores correlacionáveis.
Não há perda de reserva durante a parada: a reserva já está no PostgreSQL;
o evento estará na outbox ou na fila persistente até o processamento.

## Reentrega depois do commit e antes do ack

Comece com o sistema sem comprovantes pendentes. Pare o consumidor normal:

```sh
docker compose stop consumer
docker compose run --rm --no-deps -e CRASH_AFTER_SAVE=1 consumer
```

Deixe esse comando aberto e faça uma nova reserva pela página. O processo
temporário grava o comprovante e encerra deliberadamente com código 70 antes
do ack. Preserve sua saída (`falha_injetada_antes_ack`). Essa opção existe
somente para injetar a falha; não está habilitada no Compose normal.

```sh
docker compose exec -T api python -m scripts.audit
docker compose start consumer
docker compose logs --since 2m consumer
docker compose exec -T api python -m scripts.audit
```

O consumidor normal deve registrar `novo=False redelivered=True` seguido de
`ack_enviado`. O número de comprovantes e o identificador exibido na página
permanecem iguais aos observados depois do crash. A restrição UNIQUE sobre
`reservation_id` e o `ON CONFLICT DO NOTHING` tornam a repetição inofensiva.

## Testes automatizados com infraestrutura real

Os comandos a seguir usam os usuários/senhas de demonstração do Compose.
Se alterar `.env`, ajuste as URLs. Use banco e vhost de teste dedicados:
os testes truncam suas tabelas e purgam sua fila. Não use dados que queira manter.

```sh
docker compose exec -T postgres psql -U cinema -d postgres -c "CREATE DATABASE cinema_test;"
docker compose exec -T rabbitmq rabbitmqctl add_vhost cinema-test
docker compose exec -T rabbitmq rabbitmqctl set_permissions -p cinema-test cinema ".*" ".*" ".*"
docker compose exec -T -e TEST_DATABASE_URL=postgresql://cinema:cinema_local@postgres:5432/cinema_test -e TEST_RABBITMQ_URL=amqp://cinema:cinema_local@rabbitmq:5672/cinema-test api python -m pytest -q -ra --junitxml=/tmp/integracao.xml
```

Crie banco/vhost uma única vez. A suíte recusa URLs idênticas às da aplicação
e exige vhost terminado em `-test`. `tests/test_postgres.py` verifica:

- Disputa de 20 requisições HTTP e consulta por nova aplicação.
- Rollback da reserva se o INSERT na outbox falhar de verdade no PostgreSQL.
- Restrição única com INSERT direto e idempotência no banco.
- Publicação confirmada seguida de rollback SQL, republicação e deduplicação.
- Falha de roteamento no RabbitMQ preservando evento pendente.
- Crash em subprocesso depois do commit, reentrega real e ack após recuperação.

Esses testes não substituem o roteiro de parada do container: verifique ambos.
Para preservar os logs dos subprocessos de teste, adicione
`--basetemp=/tmp/cinema-tests` e copie esse diretório do container após a suíte.

## Indisponibilidade do broker (verificação complementar)

Pare somente RabbitMQ (`docker compose stop rabbitmq`), faça uma reserva e
consulte `scripts.audit`: o evento deve permanecer pendente. Reinicie com
`docker compose start rabbitmq`; o publicador e o consumidor tentam reconectar.
O comprovante deve aparecer. Isso não demonstra failover do broker ou do banco.

## Dados e limites

`docker compose down` mantém dados. **`docker compose down -v` apaga todos os
dados de PostgreSQL e RabbitMQ deste projeto.** Execute apenas quando desejar
reiniciar a apresentação do zero. Sem replicação, falha definitiva do disco
ou remoção dos volumes pode causar perda; persistência não equivale a backup.

O canal usa entrega pelo menos uma vez. Mensagens inválidas ficam sem ack e
serão reenviadas até correção; este projeto não adiciona uma fila de descarte.
O produtor interno gera apenas eventos do tipo conhecido.
