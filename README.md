# Cinema distribuído

Projeto acadêmico de Sistemas Distribuídos. Uma sessão fixa com 48 assentos:
seis fileiras (A–F), oito lugares em cada uma. Consulta, reserva por nome e
comprovante simples. Sem login, pagamento, catálogo ou cancelamento.

[Registro de uso de IA — Entrega 2](docs/uso-ia.md).

**Estado verificado em 26/11/2026:** **32 testes aprovados, nenhum ignorado**,
com PostgreSQL e RabbitMQ reais em banco e fila exclusivos de teste.
A parada e recuperação do consumidor foi repetida: duas reservas confirmadas
durante a interrupção receberam comprovantes após o retorno. A auditoria
terminou com **19 reservas e 19 comprovantes, sem pendências ou duplicatas**.
[Testes](artifacts/entrega-2/revisao-2026-11-26.xml) e
[recuperação](artifacts/entrega-2/revisao-2026-11-26-falha/result.json).

A versão atual está na branch `master`. A tag `entrega-1` preserva o protótipo
local e `entrega-2` preserva a validação distribuída de 17/11/2026, anterior
ao painel de seis abas. Os registros anteriores de recuperação do broker,
reentrega e persistência dos volumes permanecem em
[evidências da validação distribuída](artifacts/entrega-2/).

## Executar

Instale Docker com Compose v2 e execute na raiz do repositório:

```sh
docker compose up --build
```

Abra [http://localhost:5000](http://localhost:5000). A página tem seis abas:
visão geral e arquitetura, reservas/comprovantes, concorrência, paralelismo,
falhas e evidências. A aba de falhas consulta uma auditoria somente de leitura
e permite comparar contagens antes e depois da demonstração; parar e iniciar
containers continua sendo uma ação no terminal. O estado do consumidor não é
inferido das contagens. As evidências históricas têm data e ficam separadas
das medições feitas na execução atual. Documentos, código selecionado e
logs registrados podem ser abertos na própria página.

A comparação de desempenho permite 100 ou 20.000 cenários e uma ou três
repetições. A medição atual pode ser baixada em JSON.

O teste de disputa ocupa um assento real. A análise de desempenho não reserva.
Não há botão administrativo para derrubar serviços.

`.env.example` contém apenas valores públicos de demonstração. Os mesmos
padrões permitem iniciar sem arquivo `.env`; copie-o se quiser alterar porta,
credenciais locais ou limite de processos. Não versione senhas reais.
Esta configuração mínima requer senhas sem caracteres reservados de URL.
Somente a porta da API é exposta, em loopback.

```sh
docker compose logs -f api consumer
docker compose stop consumer
docker compose start consumer
docker compose down
```

Banco e mensagens ficam em volumes persistentes. O hostname estável do
RabbitMQ permite reencontrar o diretório de dados ao recriar seu container.
**`docker compose down -v` apaga todos os dados do projeto.**

## Arquitetura e consistência

```mermaid
flowchart LR
  Pagina[Página HTML / JavaScript] --> API[API Flask + thread outbox]
  API --> PostgreSQL[(PostgreSQL)]
  API --> RabbitMQ[RabbitMQ / fila durável]
  RabbitMQ --> Consumidor[Consumidor de comprovantes]
  Consumidor --> PostgreSQL
```

São apenas dois serviços de aplicação, cada um em seu container. PostgreSQL
e RabbitMQ também têm containers próprios. A API serve a página, consulta
assentos e grava reservas. O consumidor emite comprovantes. Separá-los permite
confirmar reservas mesmo com o consumidor parado. A API não depende da saúde
do RabbitMQ para atender reservas; o consumidor reconecta após falhas.

O consumidor é o serviço específico de emissão de comprovantes, executado
independentemente da API. Os dois compartilham PostgreSQL e módulos de acesso
a dados; portanto, há acoplamento de dados, sem isolamento completo por serviço.

**Reservas:** consistência forte para a exclusividade de cada assento. O
PostgreSQL primário arbitra INSERTs concorrentes por `UNIQUE(seat)`. Como há
uma única sessão, o assento basta para identificar essa exclusividade.
Uma transação confirma; as demais recebem violação de unicidade traduzida
em HTTP 409. Não há consulta prévia seguida de gravação desprotegida.
Cada operação abre sua própria conexão/transação, em isolamento READ COMMITTED.
A API usa um processo com threads para requisições simultâneas.

**Comprovantes:** consistência eventual. A reserva fica confirmada com
`receipt_id=null` até o consumidor persistir o comprovante. A página consulta
o estado real a cada dois segundos, sem indicadores de emissão simulados.

**Outbox e entrega pelo menos uma vez:** `cinema/db.py::reserve` grava a reserva
e o evento na mesma transação. `cinema/publisher.py::publish_one` bloqueia um
evento pendente, publica mensagem persistente na fila durável com
`mandatory=True` e confirmação do broker, e só então marca a publicação.
Se a publicação falhar, a transação reverte e o evento continua pendente.
A thread tenta novamente, sem bloquear o fluxo de novas reservas.

Se o processo cair entre a confirmação do broker e o commit da outbox, pode
republicar. Se o consumidor cair entre salvar e enviar ack, pode receber de
novo. `cinema/consumer.py::process` envia ack manual somente depois do commit.
`cinema/db.py::save_receipt` usa `UNIQUE(reservation_id)` e
`ON CONFLICT DO NOTHING`; o identificador do comprovante é determinístico.
Essas duplicatas não produzem dois comprovantes. **Não há garantia de entrega
exatamente uma vez.** [Referência oficial sobre confirms e ack](https://www.rabbitmq.com/docs/confirms).

## Paralelismo e medições

`cinema/simulation.py::simulate` simula grupos de 1 a 5 clientes procurando
blocos contíguos na mesma fileira. Cada cenário recebe uma semente própria;
as versões sequencial e paralela usam o mesmo retrato e as mesmas sementes.
`calculate` distribui lotes com `ProcessPoolExecutor` e contexto `spawn`;
`benchmark` compara todos os resultados, além de registrar checksum.

O limite é o menor entre configuração, CPUs disponíveis e quatro processos.
Uma trava permite somente uma comparação por vez na API. O retrato é lido uma
vez antes de calcular; alterações posteriores na sala não mudam esse experimento.
Não se mantém transação aberta durante o processamento e não há sleeps no cálculo.

Medição local em 16/11/2026, Python 3.14.10, Windows 11, i7-13650HX,
14 núcleos / 20 processadores lógicos, aproximadamente 16 GB de RAM:

| Experimento | Sequencial médio | Paralelo médio (4 processos) | Ganho |
|---|---:|---:|---:|
| 20.000 cenários × 80 grupos; 3 repetições | 1,671 s | 0,766 s | 2,18× |
| 100 cenários × 80 grupos; 3 repetições | 0,00886 s | 0,229 s | 0,039× |
| Docker, retrato real com 41 livres, 20.000 × 80; 3 repetições | 2,118 s | 1,073 s | 1,97× |
| Docker, 26/11/2026, retrato real com 29 livres, 20.000 × 80; 3 repetições | 1,636 s | 1,191 s | 1,37× |

Todos os resultados foram equivalentes. A carga curta demonstra a sobrecarga
de criação e comunicação dos processos. A carga maior amortiza esse custo.
Não se promete o mesmo ganho em outra máquina ou sob limite de CPU do Docker.
Na disputa SQLite medida em três rodadas, cada uma teve 1 aceite, 19 conflitos
e 0 erros. Na API com PostgreSQL, três rodadas via IPv4 também tiveram
1 aceite, 19 conflitos e 0 erros cada, com resposta média de 62–68 ms.
O cliente Python no Windows teve atraso adicional ao usar `localhost` por
tentativa IPv6; para os scripts no host prefira `http://127.0.0.1:5000`.
[Metodologia, tabelas completas e arquivos brutos](docs/benchmark.md).

## Testes e reprodução

Para ferramentas locais, use Python 3.14:

```sh
python -m venv .venv
```

Ative o ambiente com `.venv\Scripts\Activate.ps1` no PowerShell ou
`source .venv/bin/activate` no Linux/macOS. Em seguida:

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q -ra
python -m scripts.benchmark --snapshot fixtures/sala-vazia.json --repeats 3 --output artifacts/local/simulacao.json
```

Sem infraestrutura, sete testes são explicitamente ignorados. Não interprete
isso como aprovação de integração. Com o Compose em execução:

```sh
python -m scripts.concurrency --url http://127.0.0.1:5000 --seat A1
python -m scripts.benchmark_reservations --url http://127.0.0.1:5000
python -m scripts.benchmark --url http://127.0.0.1:5000 --repeats 3 --output artifacts/local/simulacao-api.json
python -m scripts.failure --url http://127.0.0.1:5000
docker compose exec -T api python -m scripts.audit
```

Use assentos livres para as disputas. O benchmark de reservas ocupa três
assentos; o script de falha ocupa outros dois. Os scripts que consultam HTTP
devem ser executados no host com acesso à porta da API.
[Roteiro de falha, reentrega real e configuração dos testes de integração](docs/falhas.md).
Os scripts da aplicação também estão disponíveis dentro da imagem Docker.

Para rodar os serviços sem containers, providencie PostgreSQL e RabbitMQ,
defina `DATABASE_URL` e `RABBITMQ_URL`, e execute `python -m cinema` e
`python -m cinema.consumer` em terminais separados. A API inicializa o esquema.

## Acessar a Entrega 1

Use uma cópia de trabalho limpa; comite suas alterações antes de trocar de versão:

```sh
git switch --detach entrega-1
python -m pip install -r requirements-dev.txt
python -m cinema
python -m scripts.concurrency --seat A1
python -m pytest -q
```

Essa tag contém instruções próprias, SQLite persistido em `cinema.db`, uma
trava local (`threading.Lock`), restrição única e comprovante síncrono.
Para retornar, use `git switch master`. A branch final usa somente PostgreSQL.

## Validação final e limites

O build e os healthchecks passaram. A interface atual tem seis abas. As evidências
visuais de 17/11 correspondem à interface anterior. O consumidor foi parado pelo terminal: reservas continuaram
confirmadas e os comprovantes foram emitidos após seu retorno. Também houve
reserva com RabbitMQ parado e posterior publicação da outbox. O teste de
reentrega real confirmou `novo=False redelivered=True` depois de crash antes do ack.

Recriar PostgreSQL e RabbitMQ com os mesmos volumes preservou todas as reservas
e uma mensagem persistente ainda na fila, consumida depois da recuperação.
[Logs e resultados](docs/falhas.md) e [benchmarks finais](docs/benchmark.md)
registram as execuções, inclusive uma tentativa de teste interrompida por
interferência de outra reserva e sua repetição isolada aprovada.

Para acessar a versão atual:

```sh
git switch master
```

A tag `entrega-2` mantém o registro histórico de 17/11; ela não contém as
alterações posteriores do painel e da documentação.

Não há cluster, replicação, backup automatizado, failover ou alta disponibilidade.
Falha do PostgreSQL impede reservas. Remover volumes ou perder o disco pode
perder dados. O Flask de desenvolvimento e as credenciais de exemplo servem
à demonstração local, não à exposição pública. Uma mensagem inválida fica
pendente até correção; não há fila de descarte neste escopo mínimo.
