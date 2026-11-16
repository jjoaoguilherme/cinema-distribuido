# Uso de IA

Pedido inicial: implementar o projeto acadêmico de reserva de 48 assentos,
com duas entregas progressivas, concorrência real, outbox, RabbitMQ,
simulação com processos, benchmarks medidos e documentação curta.

O texto integral do pedido foi fornecido pelo usuário em um anexo. Este
relatório resume decisões efetivamente tomadas durante a implementação;
não representa conversas adicionais com integrantes da equipe.

- Aceito: Flask e SQLite no protótipo; PostgreSQL e RabbitMQ na versão final.
- Aceito: apenas API e consumidor como serviços de aplicação.
- Aceito: restrição única, outbox transacional e consumidor idempotente.
- Rejeitado pelo escopo do pedido: login, pagamento, cancelamento, PDF,
  catálogo, cluster e microsserviço de benchmark.
- Critério de validação: registrar apenas execuções reais e distinguir
  testes locais de verificações que exigem infraestrutura indisponível.

## Sugestões implementadas e ajustes

- Código gerado pelo assistente: API Flask, acesso transacional ao banco,
  página sem framework, publicador, consumidor, simulação e scripts de teste.
  O assistente executou o protótipo SQLite antes de migrar; a equipe ainda
  precisa revisar o código e executar a integração em seu próprio ambiente.
- Aceito: `spawn` no ProcessPoolExecutor, porque o cálculo pode ser iniciado
  em uma thread da API; evita herdar conexões/threads através de fork.
- Aceito: identificador determinístico e UNIQUE por reserva nos comprovantes.
  A proteção principal continua sendo a restrição do banco, inclusive entre processos.
- Aceito: falha deliberada `CRASH_AFTER_SAVE=1`, restrita à configuração de
  teste, para reproduzir commit sem ack. Não se adicionou controle administrativo à página.
- Ajustado: hostname estável do RabbitMQ para preservar sua identidade ao
  recriar o container. Esse ajuste de persistência entrou no commit de testes.
- Ajustado durante a implementação: a ferramenta de patch recusou substituir
  o mesmo arquivo com duas operações; foi corrigido para uma atualização única,
  sem alterar a divisão dos commits planejados.
- Não aceito como evidência: as conexões HTTP bloqueadas pelo sandbox deram
  20 erros; o teste foi reexecutado com acesso à rede local e passou (1/19/0).
- Não aceito como evidência: testes PostgreSQL/RabbitMQ ignorados por falta
  de infraestrutura. Permanecem pendentes, sem logs de execução inventados.
- Não se alegou ganho universal: a carga principal medida ganhou 2,18×;
  a carga curta medida ficou mais lenta com processos. Ambos estão publicados.

## Prompts e interações reais

O único pedido funcional foi o texto inicial do usuário. Não houve prompts
adicionais inventados nem revisão atribuída a pessoas que não participaram.
Durante a execução, foram solicitadas autorizações operacionais para baixar
dependências, gravar commits em `.git`, acessar HTTP local, consultar hardware
e criar/publicar o repositório GitHub. Essas solicitações não modificaram o
escopo funcional. A integração GitHub foi confirmada e também havia credencial
local Git; nenhum token foi incluído no projeto ou nos resultados.

## Verificação realizada

Entrega 1: dois testes aprovados, incluindo 20 requisições HTTP reais,
persistência e validação de entrada. Três rodadas adicionais da disputa foram
medidas antes da migração. Página e arquivos estáticos responderam HTTP 200.

Versão final: 13 testes locais aprovados (domínio, capacidade, contiguidade,
determinismo e equivalência entre sequencial e processos), sete testes de
integração explicitamente ignorados. Benchmarks de CPU reais com três repetições
por volume; resultados em `artifacts/`. Não houve execução de Docker, PostgreSQL,
RabbitMQ ou teste visual da página final no navegador.

A tag `entrega-1` foi criada após validação. A tag `entrega-2` ficou condicionada
à validação distribuída real, conforme a ordem solicitada no prompt.
