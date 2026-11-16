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
