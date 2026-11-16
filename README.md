# Cinema distribuído

Projeto acadêmico de Sistemas Distribuídos: uma sessão fixa, seis fileiras
(A–F), oito assentos por fileira. Sem login, pagamento ou cancelamento.

## Evolução planejada

Entrega 1: Flask em um processo com threads, SQLite, trava local e UNIQUE
para evitar reservas duplicadas. Comprovante emitido na própria transação.

Entrega 2: dois serviços de aplicação, PostgreSQL e RabbitMQ. A API grava
reserva e outbox na mesma transação. Uma thread publica com confirmação.
O consumidor separado salva comprovantes idempotentes antes do ack.

```mermaid
flowchart LR
  Pagina[Página] --> API
  API --> PostgreSQL
  API --> RabbitMQ
  RabbitMQ --> Consumidor
  Consumidor --> PostgreSQL
```

Reservas têm consistência forte por restrição única no banco. Comprovantes
têm consistência eventual. Entrega de mensagens pelo menos uma vez.
Não há cluster, replicação nem failover de banco.

## Execução inicial

Requer Python 3.12 ou superior. Os próximos commits adicionam o protótipo,
a página e as instruções verificadas. A tag `entrega-1` preservará o SQLite;
a versão final substituirá essa persistência por PostgreSQL.

O paralelismo será uma simulação de chegada de grupos com assentos contíguos,
sem criar reservas. Serão comparadas as mesmas sementes em execução sequencial
e com ProcessPoolExecutor, sem atrasos artificiais.
