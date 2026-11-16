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

## Estado da migração

Este commit usa PostgreSQL. Defina `DATABASE_URL` antes de `python -m cinema`.
Os testes PostgreSQL exigem `TEST_DATABASE_URL` apontando para banco descartável:
eles apagam suas tabelas. Sem essa variável, são explicitamente ignorados.
A reserva grava a outbox na mesma transação; a thread da API publica com
confirmação. Defina também `RABBITMQ_URL`. Execute `python -m cinema.consumer`
em outro processo para emitir os comprovantes. Fila durável, mensagens
persistentes, ack depois do commit e UNIQUE em receipts.reservation_id permitem
reentrega sem comprovantes duplicados. A entrega é pelo menos uma vez.

## Executar a versão distribuída

Requer Docker com Compose v2. Configuração local de demonstração já tem
valores padrão; opcionalmente copie `.env.example` para `.env`.

```sh
docker compose up --build
# http://localhost:5000
docker compose logs -f api consumer
docker compose stop consumer
docker compose start consumer
docker compose down
```

São quatro containers: API, consumidor, PostgreSQL e RabbitMQ. A API não
depende da saúde do broker para atender reservas. Os volumes preservam banco
e mensagens. `docker compose down -v` APAGA todos os dados desta apresentação.
O consumidor depende da inicialização do esquema pela API.

Ambiente desta implementação: Docker não encontrado. A configuração foi
preparada, mas sua execução ainda precisa ser validada em máquina com Docker.

## Executar a Entrega 1 (na tag)

Requer Python 3.12 ou superior. No Windows use `.venv\Scripts\python`;
no Linux/macOS use `.venv/bin/python` no lugar de `python` após criar o venv.

```sh
python -m venv .venv
python -m pip install -r requirements-dev.txt
python -m cinema
# Abra http://localhost:5000
python -m scripts.concurrency --seat A1
python -m pytest -q
```

Ative o venv antes dos comandos (`.venv\Scripts\Activate.ps1` no PowerShell,
`source .venv/bin/activate` no Linux). A disputa exige assento livre e o ocupa.
O banco `cinema.db` é criado automaticamente e preservado entre reinícios.
Para apagar dados, pare a aplicação e remova explicitamente esse arquivo.
`DATABASE_PATH` pode apontar para outro arquivo SQLite.

A aplicação usa um único processo com threads do Flask. `cinema/db.py`
protege a gravação com `threading.Lock`; a coluna `seat UNIQUE` impede
duplicação também no banco. Reserva e comprovante são gravados juntos.
O servidor de desenvolvimento é suficiente apenas para esta demonstração.

Validação local: Python 3.14.10 / Windows, teste HTTP com 20 threads em
assento livre: 1 aceite, 19 conflitos, 0 erros. Os testes usam banco temporário,
verificam persistência, comprovante e entradas inválidas.

Esta versão será preservada na tag `entrega-1`. Use `git switch --detach entrega-1`
para acessá-la. A evolução final substituirá SQLite por PostgreSQL.

O paralelismo será uma simulação de chegada de grupos com assentos contíguos,
sem criar reservas. Serão comparadas as mesmas sementes em execução sequencial
e com ProcessPoolExecutor, sem atrasos artificiais.
