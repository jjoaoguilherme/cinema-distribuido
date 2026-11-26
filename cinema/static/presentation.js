(() => {
  const byId = id => document.getElementById(id);
  const tabs = [...document.querySelectorAll('[data-tab]')];
  let latestAudit = null;
  let baseline = null;
  let sawPending = false;
  let auditBusy = false;
  let evidence = null;
  let lastBenchmark = null;
  let fileRequest = 0;
  let toastTimer;

  function activate(id, focus = false) {
    const active = tabs.find(tab => tab.dataset.tab === id) || tabs[0];
    tabs.forEach(tab => {
      const chosen = tab === active;
      tab.setAttribute('aria-selected', String(chosen));
      tab.tabIndex = chosen ? 0 : -1;
      byId(tab.getAttribute('aria-controls')).hidden = !chosen;
    });
    history.replaceState(null, '', `#${active.dataset.tab}`);
    if (focus) active.focus();
  }

  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => activate(tab.dataset.tab));
    tab.addEventListener('keydown', event => {
      const moves = {ArrowRight: (index + 1) % tabs.length, ArrowLeft: (index + tabs.length - 1) % tabs.length, Home: 0, End: tabs.length - 1};
      if (event.key in moves) {
        event.preventDefault();
        activate(tabs[moves[event.key]].dataset.tab, true);
      }
    });
  });
  document.querySelectorAll('[data-go]').forEach(button => button.addEventListener('click', () => {
    activate(button.dataset.go, true);
    window.scrollTo({top: 0, behavior: 'instant'});
  }));
  document.querySelector('.brand').addEventListener('click', event => {event.preventDefault(); activate('overview');});
  window.addEventListener('hashchange', () => activate(location.hash.slice(1)));
  activate(location.hash.slice(1));

  function toast(text) {
    clearTimeout(toastTimer);
    byId('copy-status').textContent = text;
    byId('copy-status').hidden = false;
    toastTimer = setTimeout(() => {byId('copy-status').hidden = true;}, 6000);
  }

  document.querySelectorAll('[data-copy]').forEach(button => button.addEventListener('click', async () => {
    try {await navigator.clipboard.writeText(button.dataset.copy); toast('Comando copiado. Execute no terminal, na pasta do projeto.');}
    catch {toast(`Copie o comando exibido: ${button.dataset.copy}`);}
  }));

  function textRow(values) {
    const row = document.createElement('tr');
    values.forEach(value => {const cell = document.createElement('td'); cell.textContent = value; row.append(cell);});
    return row;
  }

  const auditNames = {
    reservations: 'Reservas', receipts: 'Comprovantes', pending_receipts: 'Comprovantes pendentes',
    pending_events: 'Eventos na outbox pendentes', duplicate_seats: 'Assentos duplicados', duplicate_receipts: 'Comprovantes duplicados',
  };

  function renderAudit() {
    document.querySelectorAll('[data-audit]').forEach(node => {node.textContent = latestAudit ? latestAudit.counts[node.dataset.audit] : '—';});
    byId('capture-baseline').disabled = !latestAudit;
    byId('audit-comparison').replaceChildren(...Object.entries(auditNames).map(([key, label]) => textRow([
      label, baseline ? baseline.counts[key] : '—', latestAudit ? latestAudit.counts[key] : '—',
    ])));
    if (!baseline || !latestAudit) {
      byId('recovery-reading').textContent = baseline ? 'Aguardando nova leitura do banco. A comparação anterior não confirma o estado atual.' : 'Registre as contagens iniciais para acompanhar as diferenças.';
      return;
    }
    const current = latestAudit.counts;
    const delta = current.reservations - baseline.counts.reservations;
    if (current.pending_receipts > baseline.counts.pending_receipts) sawPending = true;
    if (current.duplicate_seats || current.duplicate_receipts) {
      byId('recovery-reading').textContent = 'A auditoria encontrou duplicidade. Confira os dados e os logs antes de concluir a demonstração.';
    } else if (delta > 0 && sawPending && !current.pending_receipts && !current.pending_events && current.receipts === current.reservations) {
      byId('recovery-reading').textContent = `${delta} nova(s) reserva(s) desde o início. Foram observados comprovantes pendentes e agora as contagens estão sem pendências ou duplicatas. Confirme a recuperação nos logs; esta comparação usa contagens, não os identificadores individuais.`;
    } else if (delta > 0) {
      byId('recovery-reading').textContent = `${delta} nova(s) reserva(s). Comprovantes pendentes: ${current.pending_receipts}. Eventos na outbox pendentes: ${current.pending_events}. Ainda não há uma sequência completa de pendência e recuperação observada nesta página.`;
    } else {
      byId('recovery-reading').textContent = 'Contagens iniciais registradas. Pare o consumidor no terminal e faça uma nova reserva para acompanhar a demonstração.';
    }
  }

  async function refreshAudit() {
    if (auditBusy) return;
    auditBusy = true;
    try {
      latestAudit = await request('/api/audit', {signal: AbortSignal.timeout(7000)});
      byId('audit-status').textContent = `Leitura do banco: ${new Date(latestAudit.observed_at).toLocaleString('pt-BR')}. O estado do processo consumidor deve ser conferido no terminal.`;
      byId('audit-status').classList.remove('error');
    } catch {
      latestAudit = null;
      byId('audit-status').textContent = 'Auditoria indisponível. Não foi possível consultar o banco; as contagens atuais não foram confirmadas.';
      byId('audit-status').classList.add('error');
    } finally {auditBusy = false; renderAudit();}
  }

  byId('capture-baseline').addEventListener('click', async () => {
    if (auditBusy) {toast('Aguarde a leitura atual do banco antes de registrar o início.'); return;}
    await refreshAudit();
    if (!latestAudit) return;
    baseline = structuredClone(latestAudit);
    sawPending = false;
    byId('baseline-status').textContent = `Ponto de partida registrado em ${new Date(baseline.observed_at).toLocaleTimeString('pt-BR')}. Válido enquanto esta página permanecer aberta.`;
    renderAudit();
  });

  byId('performance').onclick = async () => {
    const count = Number(byId('performance-volume').value);
    const repeats = Number(byId('performance-repeats').value);
    byId('performance').disabled = true;
    byId('performance-output').hidden = true;
    byId('performance-result').textContent = `Processando ${repeats} repetição(ões) de ${count.toLocaleString('pt-BR')} cenários por versão…`;
    try {
      const result = await request('/api/performance', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({count, repeats})});
      lastBenchmark = {kind: 'live', observed_at: new Date().toISOString(), result};
      byId('performance-result').textContent = `Medição desta execução · ${result.processes} processos · ganho ${result.speedup.toFixed(2)}×\nResultados equivalentes: ${result.equivalent ? 'sim' : 'não'} · ${result.available_seats.length} assentos livres no retrato\n${result.simulations.toLocaleString('pt-BR')} cenários × ${result.groups_per_simulation} grupos · sementes ${result.seed_start}–${result.seed_end}\nAmbiente: Python ${result.environment.python} · ${result.environment.available_cpus} CPUs disponíveis · ${result.environment.os}`;
      const ceiling = Math.max(result.sequential_s, result.parallel_s);
      byId('sequential-bar').style.width = `${100 * result.sequential_s / ceiling}%`;
      byId('parallel-bar').style.width = `${100 * result.parallel_s / ceiling}%`;
      byId('sequential-time').textContent = `${result.sequential_s.toFixed(3)} s`;
      byId('parallel-time').textContent = `${result.parallel_s.toFixed(3)} s`;
      byId('performance-runs').replaceChildren(...result.runs.map(run => textRow([
        run.repetition, `${run.sequential_s.toFixed(3)} s`, `${run.parallel_s.toFixed(3)} s`, `${run.speedup.toFixed(2)}×`, run.equivalent ? 'Sim' : 'Não',
      ])));
      byId('performance-reading').textContent = result.speedup > 1
        ? `Nesta carga, o paralelo foi ${result.speedup.toFixed(2)} vezes mais rápido pela razão entre os tempos médios. O ganho depende do volume e dos recursos disponíveis.`
        : 'Nesta carga, o paralelo não reduziu o tempo. A criação dos processos e a comunicação têm custo; confira o volume antes de interpretar o resultado.';
      byId('performance-output').hidden = false;
    } catch (error) {byId('performance-result').textContent = `Não foi possível concluir a medição: ${error.message}`;}
    finally {byId('performance').disabled = false;}
  };

  byId('download-benchmark').addEventListener('click', () => {
    if (!lastBenchmark) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(lastBenchmark, null, 2)], {type: 'application/json'}));
    const anchor = document.createElement('a'); anchor.href = url; anchor.download = 'benchmark-execucao.json';
    anchor.click(); setTimeout(() => URL.revokeObjectURL(url), 2000);
  });

  async function showFile(key) {
    const item = evidence?.files.find(file => file.key === key);
    const ticket = ++fileRequest;
    byId('file-title').textContent = item?.title || 'Arquivo do projeto';
    byId('file-path').textContent = item?.path || '';
    byId('file-content').textContent = 'Carregando arquivo…';
    byId('file-open').href = `/presentation/files/${encodeURIComponent(key)}`;
    if (!byId('file-dialog').open) byId('file-dialog').showModal();
    try {
      const response = await fetch(`/presentation/files/${encodeURIComponent(key)}`, {signal: AbortSignal.timeout(10000)});
      if (!response.ok) throw new Error('Arquivo indisponível nesta instalação.');
      const text = await response.text();
      if (ticket === fileRequest) byId('file-content').textContent = text;
    } catch (error) {if (ticket === fileRequest) byId('file-content').textContent = error.message;}
  }
  document.querySelectorAll('[data-file]').forEach(button => button.addEventListener('click', () => showFile(button.dataset.file)));
  byId('close-file').addEventListener('click', () => byId('file-dialog').close());

  async function loadEvidence() {
    try {
      evidence = await request('/api/presentation', {signal: AbortSignal.timeout(10000)});
      const date = evidence.recorded_at ? new Date(evidence.recorded_at).toLocaleDateString('pt-BR') : 'data não disponível';
      byId('history-status').textContent = `Execuções históricas · registro de ambiente em ${date}. Estes arquivos não confirmam o estado atual dos serviços.`;
      const tests = evidence.tests;
      const audit = evidence.audit;
      const benchmark = evidence.benchmark;
      const passed = tests ? tests.tests - tests.failures - tests.errors - tests.skipped : null;
      const metrics = [
        ['Testes aprovados no registro', passed ?? '—'],
        ['Testes ignorados no registro', tests?.skipped ?? '—'],
        ['Ganho registrado em container', benchmark ? `${benchmark.speedup.toFixed(2)}×` : '—'],
        ['Duplicatas na auditoria registrada', audit ? audit.duplicate_seats + audit.duplicate_receipts : '—'],
      ];
      byId('history-summary').replaceChildren(...metrics.map(([label, value]) => {
        const box = document.createElement('div'), name = document.createElement('span'), number = document.createElement('strong');
        name.textContent = label; number.textContent = value; box.append(name, number); return box;
      }));
      if (benchmark) {
        byId('history-method').textContent = `${benchmark.simulations.toLocaleString('pt-BR')} cenários × ${benchmark.groups_per_simulation} grupos; ${benchmark.repeats} repetições, ${benchmark.processes} processos, sementes ${benchmark.seed_start}–${benchmark.seed_end}. Ambiente: ${evidence.benchmark_environment?.os || 'consulte o relatório'}; Python ${evidence.benchmark_environment?.python || 'não informado'}.`;
        byId('history-runs').replaceChildren(...benchmark.runs.map(run => textRow([
          run.repetition, `${run.sequential_s.toFixed(3)} s`, `${run.parallel_s.toFixed(3)} s`, `${run.speedup.toFixed(2)}×`,
        ])));
        byId('history-interpretation').textContent = `Médias: ${benchmark.sequential_s.toFixed(3)} s e ${benchmark.parallel_s.toFixed(3)} s. Equivalência: ${benchmark.equivalent ? 'confirmada no registro' : 'não confirmada'}. O tempo inclui criação do pool, comunicação e encerramento. Consulte o relatório para a carga curta e as limitações.`;
      } else {
        byId('history-method').textContent = 'Arquivo de benchmark histórico indisponível nesta instalação.';
      }
      byId('history-races').replaceChildren(...(evidence.races || []).map((race, i) => textRow([i + 1, race.accepted, race.conflicts, race.errors])));
      if (!evidence.races) byId('history-races').append(textRow(['Registros indisponíveis', '—', '—', '—']));
      byId('history-recovery').textContent = `Roteiro de recuperação: ${evidence.failure?.status === 'passed' ? 'aprovado no registro' : 'sem aprovação disponível'}. Persistência de volumes: ${evidence.persistence === 'passed' ? 'aprovada no registro' : 'sem aprovação disponível'}. ${audit ? `Auditoria final registrada: ${audit.reservations} reservas, ${audit.receipts} comprovantes, ${audit.pending_receipts} comprovantes pendentes e ${audit.pending_events} eventos pendentes.` : 'Auditoria registrada indisponível.'}`;
      byId('evidence-files').replaceChildren(...evidence.files.map(file => {
        const button = document.createElement('button'); button.type = 'button'; button.className = 'file-button'; button.disabled = !file.available;
        const title = document.createElement('span'), path = document.createElement('small');
        title.textContent = file.title; path.textContent = file.available ? file.path : `${file.path} · indisponível`;
        button.append(title, path); button.addEventListener('click', () => showFile(file.key)); return button;
      }));
    } catch (error) {
      byId('history-status').textContent = `Não foi possível carregar os registros: ${error.message}`;
      byId('history-status').classList.add('error');
    }
  }

  renderAudit();
  refreshAudit();
  setInterval(refreshAudit, 3000);
  loadEvidence();
})();
