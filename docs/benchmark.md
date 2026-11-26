# Benchmark — medições reais

## Revalidação em container — 26/11/2026

Retrato real com 29 assentos livres, lido uma única vez da API após o teste
de recuperação. Foram 20.000 cenários × 80 grupos, sementes 42–20041,
três repetições e quatro processos. Python 3.14.10, Linux sobre WSL2,
20 CPUs disponíveis reportadas ao processo; API, banco, fila e consumidor
estavam ativos. Não houve isolamento dos demais processos da máquina.
A medição inclui criação do pool, comunicação e encerramento, alternando
a ordem sequencial/paralelo entre repetições.

| Repetição | Sequencial (s) | Paralelo (s) | Ganho | Equivalência |
|---|---:|---:|---:|---|
| 1 | 1,6259 | 1,2602 | 1,290× | sim |
| 2 | 1,6487 | 1,0319 | 1,598× | sim |
| 3 | 1,6330 | 1,2806 | 1,275× | sim |
| Média dos tempos | 1,6359 | 1,1909 | **1,374×** | sim |

O paralelo reduziu o tempo médio em aproximadamente 27,2%. A eficiência
relativa a quatro processos foi 34,3%. Criação dos processos, comunicação,
agregação e competição por recursos limitam o ganho; suas parcelas não foram
medidas isoladamente. O retrato difere dos 41 assentos livres do ensaio de
17/11, portanto a diferença de ganho não permite concluir regressão de código.
[Resultados completos e ambiente](../artifacts/entrega-2/revisao-2026-11-26-simulacao.json).

Comando executado dentro do container da API:

```sh
python -m scripts.benchmark --url http://localhost:5000 --count 20000 --groups 80 --repeats 3 --processes 4 --output /tmp/revisao-simulacao.json
```

## Medições anteriores

Execuções de 16/11/2026 em ambiente local, sem containers, na máquina do
usuário: Windows 11 build 26200, Python 3.14.10, Intel Core i7-13650HX
(14 núcleos / 20 threads lógicas), 16.849.256.448 bytes de RAM física reportada
(aproximadamente 16 GB). [Metadados de hardware](../artifacts/ambiente.json).
Outros processos da máquina não foram isolados; não se trata de ensaio de
capacidade em ambiente controlado nem de previsão de desempenho em containers.

## Concorrência de reservas

Medição sobre o código da tag `entrega-1`, antes da migração. Um único servidor
Werkzeug com threads, SQLite temporário em disco, cliente HTTP no mesmo host.
`scripts.concurrency.race` usa 20 threads com barreira antes do envio. Cada
rodada usa um assento livre diferente no mesmo banco, sem limpar entre rodadas.
Não houve aquecimento separado; a primeira rodada está incluída.

O tempo de cada resposta foi medido com `perf_counter` no cliente até obter
os cabeçalhos/status e fechar a resposta, sem ler o corpo JSON. O tempo
total inclui criar e encerrar o executor de threads. p95 é o percentil empírico
pelo posto mais próximo (19º de 20 valores ordenados). Os status HTTP completos
e os tempos resumidos estão no [JSON bruto](../artifacts/entrega-1-concorrencia.json).

| Rodada / assento | Tentativas | Aceitas | Conflitos | Erros | Total (ms) | Resposta média (ms) | p95 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 / A1 | 20 | 1 | 19 | 0 | 140,66 | 126,56 | 135,35 |
| 2 / A2 | 20 | 1 | 19 | 0 | 35,24 | 21,62 | 29,10 |
| 3 / A3 | 20 | 1 | 19 | 0 | 32,01 | 19,45 | 27,13 |

A primeira rodada foi mais lenta. Inicialização/caches/escalonamento são
explicações possíveis, não causas isoladas por este experimento. O caminho
de escrita é serializado pela trava local e pelo SQLite. Essa disputa mede
correção e latência sob contenção, não ganho de CPU nem throughput sustentável.
Não houve duplicação nos testes de persistência e disputa realizados.

**PostgreSQL:** medições reais adicionais de 17/11 estão ao final deste relatório.
Não extrapolamos os números SQLite para a versão distribuída. Com sistema
iniciado, `python -m scripts.benchmark_reservations`
faz a mesma carga sobre a API atual e grava dados e ambiente em
`artifacts/local/concorrencia.json`. Precisa de três lugares livres e os ocupa.
O cliente na página também faz 20 fetches reais, mas o navegador pode limitar
conexões simultâneas; para a medição padronizada use o script com barreira.

## Simulação de CPU

Entrada: [retrato controlado da sala vazia](../fixtures/sala-vazia.json), 48
assentos livres. É um conjunto de dados de benchmark explicitamente definido,
não uma consulta a um banco disponível nesta máquina. Cada cenário recebe uma
semente independente e 80 chegadas de grupos de 1–5 pessoas. A análise tenta
posicionar cada grupo contíguo em uma fileira e conta clientes admitidos/recusados.
Não grava reservas nem usa espera artificial.

Para a carga principal, 20.000 cenários (1.600.000 chegadas de grupos por versão
em cada repetição), sementes 42–20041, 4 processos. Foram três repetições sobre
o mesmo conjunto de dados/sementes para verificar repetibilidade. Não se tratam
de três amostras estatísticas independentes de ocupação.

`perf_counter` mede a chamada inteira de cada versão. O paralelo inclui iniciar
o pool com `spawn`, enviar tarefas, transferir resultados e encerrar processos.
O trabalho é dividido em até 16 lotes (4 por processo) para amortizar IPC.
A ordem é sequencial/paralelo, paralelo/sequencial, sequencial/paralelo.
Não há descarte de medições, warm-up ou seleção da melhor repetição.

Comando efetivamente executado, no venv:

```sh
python -m scripts.benchmark --snapshot fixtures/sala-vazia.json --count 20000 --groups 80 --repeats 3 --processes 4 --output artifacts/simulacao.json
```

| Repetição | Sequencial (s) | Paralelo (s) | Ganho | Equivalência |
|---|---:|---:|---:|---|
| 1 | 1,6815 | 0,7358 | 2,285× | sim |
| 2 | 1,6890 | 0,8065 | 2,094× | sim |
| 3 | 1,6420 | 0,7568 | 2,170× | sim |
| Média dos tempos | 1,6708 | 0,7664 | **2,180×** | sim |

O ganho agregado é a razão entre as médias dos tempos. A equivalência compara
a lista completa de pares `(admitidos, recusados)` por cenário; não apenas totais
ou checksum. O checksum registrado permite conferir repetibilidade entre rodadas.
Os totais por repetição foram 959.999 admitidos e 3.841.302 recusados, sempre
em simulações independentes da mesma sala, não reservas efetivas.
[Resultados brutos e metadados](../artifacts/simulacao.json).

A eficiência relativa a quatro processos foi cerca de 54,5% (2,180/4).
Criação do pool, IPC, agregação serial e competição por recursos reduzem o ganho.
A CPU tem núcleos heterogêneos e outros programas estavam ativos; não medimos
separadamente a contribuição de cada gargalo. Quatro processos são um limite
conservador para deixar recursos à API e à infraestrutura.

## Verificação da sobrecarga com carga curta

O mesmo comando foi executado com `--count 100`, mantendo 80 grupos, três
repetições e quatro processos; saída em `artifacts/simulacao-curta.json`.
Sementes 42–141: 8.000 chegadas por versão por repetição.

| Repetição | Sequencial (s) | Paralelo (s) | Ganho |
|---|---:|---:|---:|
| 1 | 0,00932 | 0,22314 | 0,04175× |
| 2 | 0,00863 | 0,23244 | 0,03714× |
| 3 | 0,00862 | 0,23067 | 0,03736× |
| Média dos tempos | 0,00886 | 0,22875 | **0,03871×** |

Equivalência confirmada nas três rodadas. O paralelo foi aproximadamente
25,8 vezes mais lento nesse volume. O custo fixo domina uma tarefa pequena;
isso justifica agrupar trabalho e usar volume maior, sem fabricar ganho com
atrasos. [Arquivo bruto](../artifacts/simulacao-curta.json).

## Reproduzir com o estado real da sala

```sh
python -m scripts.benchmark --url http://localhost:5000 --count 20000 --groups 80 --repeats 3 --processes 4 --output artifacts/local/simulacao-api.json
```

O script lê uma única fotografia da API antes das repetições. A página usa
esse mesmo cálculo e permite escolher uma repetição para demonstração ou três
para benchmark. Também permite comparar a carga curta de 100 cenários com a
carga de 20.000. Os resultados atuais ficam separados dos registros históricos
e podem ser baixados em JSON, incluindo o ambiente informado pela API.
Para medir dentro do container:

```sh
docker compose exec -T api python -m scripts.benchmark --url http://localhost:5000 --repeats 3 --output /tmp/simulacao.json
```

Documente limites de CPU/memória do Docker e a localização de cliente/servidor
ao coletar novas medições. O ganho observado localmente não é garantia para
outro ambiente. Build, benchmark HTTP PostgreSQL e falha do consumidor foram
executados em 17/11: veja [resultados e logs](falhas.md).

## Validação distribuída — 17/11/2026

Mesmo host i7-13650HX, agora com Docker Desktop 4.99.0, Engine 29.9.3,
Compose 5.7.0 e containers Linux sobre WSL2 (kernel 6.18.58.1). O engine
reportou 20 CPUs e 8.161.959.936 bytes de memória disponíveis. A API não tinha
quota de CPU/memória específica de cgroup; o cálculo foi limitado a 4 processos.
Versões executadas: Python 3.14.10, PostgreSQL 17.12, RabbitMQ 4.4.0.
[Ambiente e identificadores das imagens](../artifacts/entrega-2/ambiente-docker.json).

### Disputa HTTP com PostgreSQL

Cliente Python no host Windows, API/PostgreSQL/consumidor/RabbitMQ em containers.
Mesma metodologia de 20 threads com barreira, três assentos livres distintos,
sem limpeza entre rodadas. HTTP via `127.0.0.1:5000`, para evitar a tentativa
IPv6 observada com `localhost`. Tempo total inclui inicialização do executor.

```sh
python -m scripts.benchmark_reservations --url http://127.0.0.1:5000 --output artifacts/local/concorrencia-postgres.json
```

| Rodada / assento | Tentativas | Aceitas | Conflitos | Erros | Total (ms) | Resposta média (ms) | p95 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 / B1 | 20 | 1 | 19 | 0 | 123,03 | 67,98 | 87,59 |
| 2 / B2 | 20 | 1 | 19 | 0 | 84,86 | 62,17 | 75,69 |
| 3 / B3 | 20 | 1 | 19 | 0 | 85,71 | 65,16 | 77,50 |

[Status e medições brutas](../artifacts/entrega-2/concorrencia-postgres-ipv4.json).
Conexão ao banco por operação, travessia host/container, escalonamento e
contenção na restrição única compõem o custo. Não isolamos a parcela de cada
fator. Não se pode atribuir a diferença em relação ao SQLite somente ao banco,
pois também mudaram topologia, serviços ativos e ambiente de execução.

Uma primeira medição via `localhost` também teve 1 aceite/19 conflitos/0 erros
por rodada, mas respostas médias de 2.106,91 / 2.107,03 / 2.126,67 ms.
O diagnóstico repetiu três GETs de saúde: localhost levou 2.083–2.160 ms,
enquanto IPv4 explícito levou 11,94–37,23 ms. `localhost` resolveu para IPv4
e IPv6; a conexão direta a `::1` foi recusada após 2.023 ms. Como o Compose
publica a porta somente em IPv4, os dados sustentam que a tentativa IPv6 explica
o atraso adicional neste cliente Windows. Não é tempo de transação PostgreSQL.
Preservamos [a medição inicial](../artifacts/entrega-2/concorrencia-postgres.json)
e [o diagnóstico](../artifacts/entrega-2/rede-host.json), sem descartá-los.

### Simulação dentro do container da API

Retrato real consultado da API: 41 assentos livres (sete reservas existentes).
O JSON registra todos os assentos utilizados como entrada. Foram 20.000 cenários
× 80 grupos, sementes 42–20041, três repetições, quatro processos, mesma
comparação completa e alternância de ordem descritas anteriormente.

```sh
docker compose exec -T api python -m scripts.benchmark --url http://localhost:5000 --count 20000 --groups 80 --repeats 3 --processes 4 --output /tmp/simulacao-container.json
```

| Repetição | Sequencial (s) | Paralelo (s) | Ganho | Equivalência |
|---|---:|---:|---:|---|
| 1 | 2,40088 | 1,13431 | 2,1166× | sim |
| 2 | 2,09874 | 1,18083 | 1,7773× | sim |
| 3 | 1,85574 | 0,90344 | 2,0541× | sim |
| Média dos tempos | 2,11845 | 1,07286 | **1,9746×** | sim |

[Resultados brutos](../artifacts/entrega-2/simulacao-container.json).
Cada repetição somou 820.000 clientes admitidos e 3.981.301 recusados nos
cenários independentes. A eficiência relativa aos quatro processos foi cerca
de 49,4%. O custo de spawn, comunicação, agregação e competição pelos recursos
da VM permanece incluído. Os números não são uma comparação direta entre
Windows e Linux: o retrato agora tem 41 livres, antes tinha 48, além das
diferenças de ambiente. Não houve outro benchmark de CPU concorrente.

Na página, uma execução adicional de verificação do botão mediu 2,316 s contra
1,134 s (2,04×), com o mesmo retrato de 41 lugares e resultados equivalentes.
É uma repetição de demonstração, separada da tabela acima.
[Registro do navegador](../artifacts/entrega-2/navegador.json) e
[captura da página](../artifacts/entrega-2/pagina-desempenho.jpg).
