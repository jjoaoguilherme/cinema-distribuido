# Benchmark — medições reais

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

**PostgreSQL: pendente.** Não extrapolamos os números SQLite para a versão
distribuída. Com sistema iniciado, `python -m scripts.benchmark_reservations`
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
esse mesmo cálculo com uma repetição para demonstração; não substitui o ensaio
de três repetições. Para medir dentro do container:

```sh
docker compose exec -T api python -m scripts.benchmark --url http://localhost:5000 --repeats 3 --output /tmp/simulacao.json
```

Documente limites de CPU/memória do Docker e a localização de cliente/servidor
ao coletar novas medições. O ganho observado localmente não é garantia para
outro ambiente. Build, benchmark HTTP PostgreSQL e falha do consumidor ainda
precisam de execução real: veja [roteiro e registros esperados](falhas.md).
