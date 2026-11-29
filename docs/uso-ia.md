# Registro de uso de IA — Entrega 2




## Atividades com geração pela IA e revisão da equipe

### 1. Adaptação dos testes para PostgreSQL e concorrência

**Justificativa:** Utilizamos IA para auxiliar na adaptação dos testes existentes à troca do SQLite pelo PostgreSQL e às novas necessidades da versão distribuída.

**Itens aproveitados da resposta da IA:**

- Configuração de uma conexão com banco exclusivo para testes.
- Adaptação das verificações de persistência das reservas.
- Teste de solicitações concorrentes ao mesmo assento, verificando uma confirmação e conflitos nas demais.
- Verificações das restrições de unicidade e da ausência de reservas duplicadas.

**Revisão realizada:** Conferimos os resultados esperados, executamos os testes e analisamos possíveis falhas.

### 2. Atualização da página para comprovantes pendentes

**Justificativa:** Utilizamos IA para adaptar a interface à emissão assíncrona dos comprovantes.

**Itens aproveitados da resposta da IA:**

- Consulta periódica à API para atualizar as reservas.
- Exibição dos estados “pendente” e “emitido”.
- Atualização do identificador do comprovante após seu processamento.
- Mensagens para diferenciar uma reserva confirmada de um comprovante ainda não emitido.

**Revisão realizada:** Conferimos se a página mostrava o estado retornado pelo sistema e acompanhamos a atualização após a recuperação do consumidor.

### 3. Elaboração do diagrama em Mermaid

**Justificativa:** Utilizamos IA para transformar a arquitetura definida pela equipe em uma representação visual.

**Itens aproveitados da resposta da IA:**

- Sintaxe do diagrama em Mermaid.
- Representação da página, API, PostgreSQL, RabbitMQ e consumidor.
- Setas indicando o fluxo de reservas e mensagens.
- Organização visual das responsabilidades dos componentes.

**Revisão realizada:** Conferimos se as conexões representadas correspondiam à implementação.

### 4. Automação da coleta e exportação das medições

**Justificativa:** Utilizamos IA para reduzir o trabalho manual de repetir experimentos e registrar seus resultados.

**Itens aproveitados da resposta da IA:**

- Scripts para executar as repetições do benchmark.
- Registro dos tempos sequenciais e paralelos.
- Exportação dos resultados em JSON.
- Registro dos parâmetros utilizados, como volume, sementes e quantidade de processos.
- Coleta de informações do ambiente de execução.

**Revisão realizada:** Conferimos se os scripts executavam a carga definida e se os arquivos exportados continham os resultados produzidos.

### 5. Organização de tabelas e gráficos

**Justificativa:** Utilizamos IA para apresentar as medições de maneira clara e facilitar a comparação de desempenho.

**Itens aproveitados da resposta da IA:**

- Tabelas com os tempos de cada repetição.
- Apresentação das médias e do ganho calculado.
- Barras comparando a duração das versões sequencial e paralela.
- Identificação da equivalência dos resultados.
- Separação entre medições históricas e resultados da execução atual.

**Revisão realizada:** Conferimos os valores apresentados com os registros das medições, preservando também resultados em que o paralelismo não trouxe vantagem.

### 6. Testes de falha e recuperação do consumidor

**Justificativa:** Utilizamos IA para construir uma sequência reproduzível de interrupção e recuperação do serviço de comprovantes.

**Itens aproveitados da resposta da IA:**

- Comandos para parar e iniciar o consumidor.
- Script para criar reservas durante a interrupção.
- Verificação de comprovantes pendentes enquanto o consumidor estava parado.
- Verificação da emissão após seu retorno.
- Coleta de logs e resultados do experimento.

**Revisão realizada:** Conferimos se as reservas continuavam sendo confirmadas e se os comprovantes eram emitidos após a recuperação.

### 7. Testes de reentrega, indisponibilidade do broker e persistência

**Justificativa:** Utilizamos IA para construir verificações de falhas que exigiam controlar a ordem de publicação, gravação e confirmação das mensagens.

**Itens aproveitados da resposta da IA:**

- Teste de interrupção após salvar o comprovante e antes de enviar o ack.
- Verificação da reentrega sem criação de outro comprovante.
- Procedimento de reserva com RabbitMQ indisponível.
- Conferência dos eventos preservados na outbox.
- Procedimento para verificar dados e mensagens após recriar containers com os mesmos volumes.

**Revisão realizada:** Analisamos os registros para conferir recuperação, persistência e ausência de duplicidade.

### 8. Automação dos testes e da auditoria

**Justificativa:** Utilizamos IA para facilitar a conferência do estado dos dados após os experimentos.

**Itens aproveitados da resposta da IA:**

- Consultas para contar reservas e comprovantes.
- Contagem de eventos ainda não publicados.
- Identificação de reservas com comprovante pendente.
- Consultas para procurar assentos e comprovantes duplicados.
- Organização das verificações em scripts executáveis.

**Revisão realizada:** Conferimos o significado de cada contagem e comparamos os resultados com o comportamento observado.

### 9. Controles e resultados de desempenho na interface

**Justificativa:** Utilizamos IA para permitir a execução e o acompanhamento do benchmark pela página.

**Itens aproveitados da resposta da IA:**

- Seleção do número de cenários e repetições.
- Requisição à API para iniciar a comparação.
- Indicação de processamento em andamento.
- Exibição dos tempos, processos utilizados, ganho e equivalência.
- Download do resultado da medição em JSON.

**Revisão realizada:** Conferimos se os controles enviavam os parâmetros corretos e se os resultados exibidos vinham da execução real.

### 10. Formatação e revisão da documentação

**Justificativa:** Utilizamos IA para melhorar a organização e a clareza da documentação técnica.

**Itens aproveitados da resposta da IA:**

- Organização do README e dos documentos de benchmark e falhas.
- Revisão da redação e dos termos técnicos.
- Formatação de tabelas, comandos e links.
- Identificação de referências desatualizadas.
- Separação entre resultados históricos, verificações atuais e limitações.

**Revisão realizada:** Conferimos as explicações com o código e as evidências, removendo afirmações que não correspondiam ao estado do projeto.

## Atividades realizadas com auxílio de IA

### 11. Inicialização da API e do publicador

**Justificativa:** Consultamos a IA para esclarecer como executar o publicador em segundo plano dentro do serviço da API.

**Itens aproveitados da resposta da IA:**

- Explicações sobre a utilização de uma thread.
- Orientações para iniciar o publicador junto com a aplicação.
- Uso de um sinal de encerramento para controlar a rotina.
- Esclarecimento da diferença entre a thread do publicador e o processo separado do consumidor.

**Aplicação:** As orientações apoiaram a adaptação do ciclo de inicialização e encerramento da aplicação.

### 12. Dependências e configurações de conexão

**Justificativa:** Consultamos a IA para esclarecer os ajustes necessários às bibliotecas e conexões da versão distribuída.

**Itens aproveitados da resposta da IA:**

- Orientações sobre as dependências do PostgreSQL e do RabbitMQ.
- Formato das URLs de conexão.
- Utilização de variáveis de ambiente.
- Configuração de endereços e portas entre os containers.
- Distinção entre configurações da aplicação e dos testes.

**Aplicação:** Utilizamos essas orientações para ajustar as dependências e conferir a comunicação com os serviços.

### 13. Instruções de execução

**Justificativa:** Consultamos a IA para organizar instruções que permitissem reproduzir a execução do projeto.

**Itens aproveitados da resposta da IA:**

- Sequência de comandos para construir e iniciar os containers.
- Comandos de consulta aos logs.
- Instruções para executar testes e benchmarks.
- Comandos para parar e recuperar o consumidor.
- Explicação sobre a preservação dos volumes e os efeitos de sua remoção.

**Aplicação:** Incorporamos as orientações à documentação após conferir sua correspondência com o ambiente utilizado.

### 14. Configuração do RabbitMQ

**Justificativa:** Consultamos a IA para compreender as opções da biblioteca necessárias à comunicação assíncrona persistente.

**Itens aproveitados da resposta da IA:**

- Declaração de fila durável.
- Configuração de mensagens persistentes.
- Explicação da confirmação de publicação pelo broker.
- Diferença entre confirmação de publicação e ack do consumidor.
- Orientações de configuração da conexão.

**Aplicação:** As explicações apoiaram a configuração da fila e a compreensão das garantias e limitações do envio de mensagens.

### 15. Reconexão e novas tentativas

**Justificativa:** Consultamos a IA para esclarecer como retomar o processamento após uma indisponibilidade temporária.

**Itens aproveitados da resposta da IA:**

- Estrutura de repetição das tentativas de conexão.
- Intervalos entre novas tentativas.
- Tratamento de erros de comunicação.
- Encerramento das conexões antes de tentar novamente.
- Registro de falhas e reconexões nos logs.

**Aplicação:** Utilizamos essas orientações na configuração da recuperação do publicador e do consumidor.

### 16. Representação dos assentos por bits

**Justificativa:** Consultamos a IA para compreender as operações de bits utilizadas na representação da sala.

**Itens aproveitados da resposta da IA:**

- Explicação de como cada bit representa um assento.
- Conversão dos assentos disponíveis em máscaras por fileira.
- Uso de deslocamentos e operações lógicas para localizar blocos contíguos.
- Atualização da máscara após acomodar um grupo.
- Exemplos de fileiras com lugares livres separados por assentos ocupados.

**Aplicação:** As explicações apoiaram a compreensão e a adaptação dessa representação, preservando a regra de acomodar grupos na mesma fileira.

### 17. Configuração do processamento paralelo

**Justificativa:** Consultamos a IA para esclarecer o uso das ferramentas de execução em múltiplos processos.

**Itens aproveitados da resposta da IA:**

- Utilização de `ProcessPoolExecutor`.
- Configuração do método de criação de processos `spawn`.
- Definição do número máximo de trabalhadores.
- Orientações sobre envio de tarefas e recebimento dos resultados.
- Explicações sobre os custos de criação e comunicação dos processos.

**Aplicação:** Utilizamos o auxílio na configuração do executor, mantendo as mesmas entradas nas versões sequencial e paralela.

### 18. Configuração do Docker

**Justificativa:** Consultamos a IA para configurar um ambiente reproduzível com os componentes executados separadamente.

**Itens aproveitados da resposta da IA:**

- Estrutura do Dockerfile.
- Definição dos quatro serviços no Compose.
- Configuração das variáveis de ambiente e da comunicação interna.
- Volumes persistentes para PostgreSQL e RabbitMQ.
- Verificações de saúde e dependências de inicialização.
- Comandos para construir, iniciar, parar e consultar os serviços.

**Aplicação:** As orientações apoiaram a configuração e a verificação do ambiente distribuído.

### 19. Organização dos commits e das versões

**Justificativa:** Consultamos a IA para auxiliar no uso do Git e na identificação das versões das entregas.

**Itens aproveitados da resposta da IA:**

- Comandos para consultar alterações antes de registrá-las.
- Sugestões de mensagens de commit.
- Orientações para enviar alterações ao GitHub.
- Uso de tags para preservar versões anteriores.
- Distinção entre a versão histórica da tag `entrega-2` e a versão atual da branch `master`.

**Aplicação:** Utilizamos o auxílio para registrar e publicar as alterações, mantendo acessível o histórico da Entrega 1.
