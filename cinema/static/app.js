let selected = null;
let current = null;
let refreshing = false;
const el = id => document.getElementById(id);

async function request(path, options = {}) {
  const response = await fetch(path, {...options, signal: AbortSignal.timeout(120000)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `Erro HTTP ${response.status}`);
  return data;
}

async function refresh() {
  if (refreshing) return;
  refreshing = true;
  try {
    current = await request('/api/state');
    el('connection').textContent = '';
    if (current.seats.find(s => s.id === selected)?.reserved) selected = null;
    const buttons = current.seats.map(seat => {
      const button = document.createElement('button');
      button.className = 'seat';
      button.textContent = seat.id;
      button.disabled = seat.reserved;
      button.setAttribute('aria-label', `${seat.id}: ${seat.reserved ? 'reservado' : 'livre'}`);
      button.setAttribute('aria-pressed', String(selected === seat.id));
      button.onclick = () => { selected = seat.id; refresh(); };
      return button;
    });
    el('seats').replaceChildren(...buttons);
    const previous = el('race-seat').value;
    const options = current.seats.filter(s => !s.reserved).map(s => new Option(s.id, s.id));
    el('race-seat').replaceChildren(...options);
    if (options.some(o => o.value === previous)) el('race-seat').value = previous;
    const rows = current.reservations.map(row => {
      const card = document.createElement('article'); card.className = 'reservation';
      const title = document.createElement('strong'); title.textContent = `${row.seat} · ${row.name}`;
      const receipt = document.createElement('p'); receipt.className = 'receipt';
      receipt.textContent = row.receipt_id
        ? `Emitido · Comprovante ${row.receipt_id} · Reserva ${row.id} · ${row.created_at}`
        : `Pendente · Reserva confirmada ${row.id}`;
      if (!row.receipt_id) receipt.classList.add('pending');
      card.append(title, receipt); return card;
    });
    el('reservations').replaceChildren(...rows);
    if (!rows.length) el('reservations').textContent = 'Nenhuma reserva registrada.';
  } catch (error) { el('connection').textContent = `Falha ao atualizar: ${error.message}`; }
  finally { refreshing = false; }
}

el('booking').onsubmit = async event => {
  event.preventDefault();
  if (!selected) { el('booking-result').textContent = 'Selecione um assento livre.'; return; }
  el('reserve').disabled = true;
  try {
    const row = await request('/api/reservations', {method:'POST',
      headers:{'Content-Type':'application/json'}, body:JSON.stringify({name:el('name').value, seat:selected})});
    el('booking-result').textContent = `Reserva confirmada para ${row.seat}. Identificador: ${row.id}`;
    selected = null;
  } catch (error) { el('booking-result').textContent = error.message; }
  finally { el('reserve').disabled = false; await refresh(); }
};

el('race').onclick = async () => {
  const seat = el('race-seat').value;
  if (!seat) { el('race-result').textContent = 'Não há assentos livres.'; return; }
  el('race').disabled = true; el('race-result').textContent = 'Enviando 20 requisições…';
  const start = performance.now();
  const results = await Promise.all(Array.from({length:20}, async (_, i) => {
    const begin = performance.now();
    try {
      const response = await fetch('/api/reservations', {method:'POST',
        headers:{'Content-Type':'application/json'}, signal:AbortSignal.timeout(30000),
        body:JSON.stringify({seat, name:`Disputa ${i + 1}`})});
      await response.text();
      return {status:response.status, ms:performance.now() - begin};
    } catch { return {status:0, ms:performance.now() - begin}; }
  }));
  const count = status => results.filter(r => r.status === status).length;
  const times = results.map(r => r.ms).sort((a,b) => a-b);
  el('race-result').textContent = `${seat} · Tentativas: 20\nAceitas: ${count(201)} · Conflitos: ${count(409)} · Erros: ${20-count(201)-count(409)}\nTempo total: ${(performance.now()-start).toFixed(1)} ms\nResposta média: ${(times.reduce((a,b)=>a+b,0)/20).toFixed(1)} ms · p95: ${times[18].toFixed(1)} ms`;
  el('race').disabled = false; await refresh();
};

el('performance').onclick = async () => {
  el('performance').disabled = true;
  el('performance-result').textContent = 'Processando simulação sequencial e paralela… Isso pode levar alguns segundos.';
  try {
    const r = await request('/api/performance', {method:'POST'});
    el('performance-result').textContent = `Sequencial: ${r.sequential_s.toFixed(3)} s · Paralelo: ${r.parallel_s.toFixed(3)} s\nProcessos: ${r.processes} · Ganho: ${r.speedup.toFixed(2)}×\nResultados equivalentes: ${r.equivalent ? 'sim' : 'não'}\nClientes por cenário: ${r.mean_admitted_clients.toFixed(1)} admitidos · ${r.mean_refused_clients.toFixed(1)} recusados\nRetrato: ${r.available_seats.length} assentos livres · ${r.simulations} cenários · Sementes ${r.seed_start}–${r.seed_end}`;
  } catch (error) { el('performance-result').textContent = error.message; }
  finally { el('performance').disabled = false; }
};

refresh();
setInterval(refresh, 2000);
