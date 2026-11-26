let selected = null;
let refreshing = false;
let bookingBusy = false;
let raceBusy = false;
const el = id => document.getElementById(id);

async function request(path, options = {}) {
  const response = await fetch(path, {...options, signal: options.signal || AbortSignal.timeout(120000)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `Erro HTTP ${response.status}`);
  return data;
}

async function refresh() {
  if (refreshing) return;
  refreshing = true;
  try {
    const current = await request('/api/state', {signal: AbortSignal.timeout(7000)});
    el('connection').textContent = `API e banco respondendo · ${new Date().toLocaleTimeString('pt-BR')}`;
    el('connection').classList.remove('unavailable');
    el('reserve').disabled = bookingBusy;
    el('race').disabled = raceBusy;
    el('free-count').textContent = current.seats.filter(s => !s.reserved).length;
    el('reserved-count').textContent = current.reservations.length;
    el('receipt-count').textContent = current.reservations.filter(r => r.receipt_id).length;
    el('pending-count').textContent = current.reservations.filter(r => !r.receipt_id).length;
    if (current.seats.find(s => s.id === selected)?.reserved) selected = null;
    const buttons = current.seats.map(seat => {
      const button = document.createElement('button');
      button.className = 'seat';
      button.textContent = seat.id;
      button.disabled = seat.reserved;
      button.setAttribute('aria-label', `${seat.id}: ${seat.reserved ? 'reservado' : 'livre'}`);
      button.setAttribute('aria-pressed', String(selected === seat.id));
      button.onclick = () => {
        selected = seat.id;
        el('selected-seat').textContent = `Assento ${selected} selecionado`;
        buttons.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
      };
      return button;
    });
    el('seats').replaceChildren(...buttons);
    el('selected-seat').textContent = selected ? `Assento ${selected} selecionado` : 'Nenhum assento selecionado';
    const previous = el('race-seat').value;
    const options = current.seats.filter(s => !s.reserved).map(s => new Option(s.id, s.id));
    el('race-seat').replaceChildren(...options);
    if (options.some(o => o.value === previous)) el('race-seat').value = previous;
    const rows = current.reservations.map(row => {
      const card = document.createElement('article'); card.className = 'reservation';
      const top = document.createElement('div'); top.className = 'reservation-top';
      const title = document.createElement('strong'); title.textContent = `${row.seat} · ${row.name}`;
      const badge = document.createElement('span'); badge.className = `receipt-badge${row.receipt_id ? '' : ' pending'}`;
      badge.textContent = row.receipt_id ? 'Emitido' : 'Pendente';
      top.append(title, badge);
      const receipt = document.createElement('p'); receipt.className = 'receipt';
      receipt.textContent = row.receipt_id
        ? `Comprovante ${row.receipt_id}`
        : 'Reserva confirmada. Aguardando emissão do comprovante.';
      const identifier = document.createElement('p'); identifier.className = 'receipt-id';
      identifier.textContent = `Reserva ${row.id}`;
      if (!row.receipt_id) receipt.classList.add('pending');
      card.append(top, receipt, identifier); return card;
    });
    el('reservations').replaceChildren(...rows);
    if (!rows.length) el('reservations').textContent = 'Nenhuma reserva registrada.';
  } catch (error) {
    el('connection').textContent = 'Sem atualização · API ou banco indisponível';
    el('connection').classList.add('unavailable');
    el('reserve').disabled = true;
    el('race').disabled = true;
    for (const id of ['free-count', 'reserved-count', 'receipt-count', 'pending-count']) el(id).textContent = '—';
  }
  finally { refreshing = false; }
}

el('booking').onsubmit = async event => {
  event.preventDefault();
  if (!selected) { el('booking-result').textContent = 'Selecione um assento livre.'; return; }
  el('reserve').disabled = true;
  bookingBusy = true;
  try {
    const row = await request('/api/reservations', {method:'POST',
      headers:{'Content-Type':'application/json'}, body:JSON.stringify({name:el('name').value, seat:selected})});
    el('booking-result').textContent = `Reserva confirmada para ${row.seat}. Identificador: ${row.id}`;
    selected = null;
  } catch (error) { el('booking-result').textContent = error.message; }
  finally { bookingBusy = false; el('reserve').disabled = false; await refresh(); }
};

el('race').onclick = async () => {
  const seat = el('race-seat').value;
  if (!seat) { el('race-result').textContent = 'Não há assentos livres.'; return; }
  el('race').disabled = true; el('race-result').textContent = 'Enviando 20 requisições…';
  raceBusy = true;
  el('race-details').hidden = true;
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
  el('race-responses').replaceChildren(...results.map((r, i) => {
    const cell = document.createElement('div');
    cell.className = `response-cell${r.status === 201 ? ' accepted' : r.status === 409 ? '' : ' error'}`;
    const status = document.createElement('strong'); status.textContent = r.status || 'Rede';
    const attempt = document.createElement('span'); attempt.textContent = `Tentativa ${i + 1}`;
    cell.append(status, attempt); return cell;
  }));
  el('race-details').hidden = false;
  raceBusy = false;
  el('race').disabled = false; await refresh();
};

refresh();
setInterval(refresh, 2000);
