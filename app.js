const fmt = (v, f) => (v === null || v === undefined) ? null : f(v);
const brl = v => 'R$ ' + (v/1e6).toLocaleString('pt-BR', {maximumFractionDigits: 1}) + ' mi';
const num = v => v.toLocaleString('pt-BR', {maximumFractionDigits: 1});
const catlabel = {indigenous_land: 'Terra indígena', federal_protected_area_integral_protection: 'UC · proteção integral', federal_protected_area_sustainable_use: 'UC · uso sustentável'};

Promise.all([
  fetch('data/ucs.json').then(r => r.json()),
  fetch('data/ranking_nacional.json').then(r => r.json()),
  fetch('data/embargo_credito.json').then(r => r.json())
]).then(([ucsd, rank, emb]) => {

  // KPIs
  const totalHa = rank.rows.reduce((s, r) => s + r.area_ha, 0);
  const embTot = Object.values(emb.por_uf).reduce((s, u) => s + u.embargos, 0);
  const embVal = Object.values(emb.por_uf).reduce((s, u) => s + u.valor, 0);
  document.getElementById('kpis').innerHTML = [
    [rank.rows.length, 'territórios federais com alertas'],
    [num(Math.round(totalHa)) + ' ha', 'alertados jan/2025–nov/2026'],
    [embTot + ' embargos', 'com crédito na janela (BA, MA, MG)'],
    [brl(embVal), 'em parcelas de crédito vinculadas'],
    ['7 áreas', 'com drift de embeddings medido']
  ].map(k => `<div class="kpi"><strong>${k[0]}</strong><span>${k[1]}</span></div>`).join('');

  // Mapa
  const map = L.map('mapa').setView([-10, -52], 4);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {attribution: '&copy; OpenStreetMap'}).addTo(map);
  const show = u => {
    const ficha = document.getElementById('ficha');
    ficha.hidden = false;
    const li = [
      fmt(u.alertas_mb, v => `${v} alertas MapBiomas (${num(u.area_mb_ha)} ha), jan/2025–nov/2026`),
      fmt(u.drift_pct, v => `drift de embeddings em ${String(v).replace('.', ',')}% das células (amostra 2017–2025)`),
      fmt(u.car_pct, v => `${String(v).replace('.', ',')}% da área coberta por ${u.cars_n} CARs privados`),
      fmt(u.credito_rural, v => `${brl(v)} de crédito rural público vinculado`),
      fmt(u.supressao_km2, v => `supressão recente deduplicada: ${num(v)} km² (DETER)`)
    ].filter(Boolean).map(x => `<li>${x}</li>`).join('');
    ficha.innerHTML = `<h3>${u.nome}</h3><p>${u.tipo}, ${u.uf}</p><ul>${li}</ul><p class="nota">${u.status || ''}</p>`;
    ficha.scrollIntoView({behavior: 'smooth', block: 'nearest'});
  };

  // Cards "Sob a lupa"
  const cards = document.getElementById('cards');
  ucsd.ucs.forEach(u => {
    const b = document.createElement('button');
    b.className = 'card';
    b.innerHTML = `<strong>${u.nome}</strong><span>${u.tipo} · ${u.uf}</span><span>${
      u.alertas_mb ? `${u.alertas_mb} alertas · ${num(u.area_mb_ha)} ha` :
      u.car_pct ? `${String(u.car_pct).replace('.', ',')}% em CAR · ${u.cars_n} imóveis` : ''
    }${u.drift_pct ? ` · drift ${String(u.drift_pct).replace('.', ',')}%` : ''}</span>`;
    b.onclick = () => { show(u); if (u.lat) map.setView([u.lat, u.lon], 7); };
    cards.appendChild(b);
    if (u.lat) L.marker([u.lat, u.lon]).addTo(map).bindPopup(u.nome).on('click', () => show(u));
  });

  // Ranking nacional interativo
  const tb = document.querySelector('#ranking tbody');
  let cat = '', q = '';
  const render = () => {
    const rows = rank.rows.filter(r => (!cat || r.cat === cat) && (!q || r.nome.toLowerCase().includes(q)));
    tb.innerHTML = rows.map((r, i) =>
      `<tr><td>${i + 1}</td><td>${r.nome}</td><td>${catlabel[r.cat]}</td><td>${r.alertas}</td><td>${num(r.area_ha)}</td></tr>`).join('');
    document.getElementById('ranking-aviso').textContent =
      `${rows.length} de ${rank.rows.length} territórios. Fonte: ${rank.fonte}.`;
  };
  document.querySelectorAll('#filtros button').forEach(b => b.onclick = () => {
    document.querySelectorAll('#filtros button').forEach(x => x.classList.remove('ativo'));
    b.classList.add('ativo'); cat = b.dataset.cat; render();
  });
  document.getElementById('busca').oninput = e => { q = e.target.value.toLowerCase(); render(); };
  render();

  // Embargo x crédito
  document.getElementById('embargo-uf').innerHTML = Object.entries(emb.por_uf).map(([uf, a]) =>
    `<div class="kpi"><strong>${uf}</strong><span>${a.embargos} embargos · ${brl(a.valor)} vinculados (${a.embargos_vigentes} vigentes, ${brl(a.valor_vigentes)})</span></div>`).join('');
  document.querySelector('#embargo-mun tbody').innerHTML = emb.top_municipios.map(m =>
    `<tr><td>${m.municipio}</td><td>${m.uf}</td><td>${m.embargos}</td><td>${brl(m.valor)}</td></tr>`).join('');
  document.getElementById('embargo-aviso').textContent = emb.fonte;

  // Investigar ao vivo (API; fallback para os JSONs quando a API não está no ar)
  const dl = document.getElementById('territorios');
  rank.rows.forEach(r => { const o = document.createElement('option'); o.value = r.nome; dl.appendChild(o); });
  ucsd.ucs.forEach(u => { const o = document.createElement('option'); o.value = u.nome; dl.appendChild(o); });
  const API = window.PLANET_SIGNAL_API || '';
  const out = document.getElementById('vivo-out');
  const renderVivo = d => {
    const det = d.deter, pro = d.prodes;
    const linhas = [
      `<li><strong>DETER ao vivo (desde ${det.periodo_inicio}):</strong> ${det.alertas} alertas, ${num(det.area_ha)} ha${det.ultimo ? `, último em ${det.ultimo}` : ''}. Classes: ${Object.entries(det.classes).map(([c, n]) => `${c} (${n})`).join(', ') || '—'}${det.parcial ? ' · resultado parcial (volume alto)' : ''}</li>`,
      `<li><strong>PRODES ao vivo (desde ${pro.desde_ano}):</strong> ${pro.poligonos} polígonos, ${num(pro.area_ha)} ha. Por ano: ${Object.entries(pro.por_ano).sort().map(([a, n]) => `${a}: ${n}`).join(' · ') || '—'}</li>`,
      d.car ? `<li><strong>CAR/crédito (pré-computado):</strong> ${d.car.car_pct != null ? String(d.car.car_pct).replace('.', ',') + '% da área em ' + d.car.cars_n + ' CARs · ' : ''}${d.car.credito_rural != null ? brl(d.car.credito_rural) + ' de crédito vinculado · ' : ''}<em>${d.car.rotulo}</em></li>` : '',
      ...d.notas.map(n => `<li class="nota">${n}</li>`)
    ].filter(Boolean).join('');
    out.innerHTML = `<h3>${d.consulta} <span class="badge">ao vivo</span></h3>
      <p>${d.tipo} · geometria: ${d.fonte_geometria} · calculado em ${d.gerado_em.replace('T', ' ').slice(0, 19)} UTC</p>
      <ul>${linhas}</ul>`;
    out.hidden = false;
    out.scrollIntoView({behavior: 'smooth', block: 'nearest'});
  };
  const investigarVivo = async () => {
    const nome = document.getElementById('vivo-q').value.trim();
    if (!nome) return;
    out.hidden = false;
    out.innerHTML = '<p class="nota">Consulta ao vivo iniciando… Se o serviço estiver hibernando (plano gratuito), a primeira resposta leva ~1 minuto.</p>';
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 90000);
    try {
      const r = await fetch(`${API}/api/investigar?nome=${encodeURIComponent(nome)}`, {signal: ctrl.signal});
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.status);
      renderVivo(await r.json());
    } catch (e) {
      const frio = e.name === 'AbortError' || /Failed to fetch|NetworkError|Load failed/i.test(String(e));
      const u = ucsd.ucs.find(x => x.nome.toLowerCase() === nome.toLowerCase());
      const msg = frio
        ? 'A consulta ao vivo ainda está acordando — o serviço gratuito hiberna sem uso. Aguarde alguns segundos e clique em Investigar de novo.'
        : `Consulta viva indisponível agora (${String(e).slice(0, 120)}).`;
      out.innerHTML = `<p class="nota">${msg} ${u ? 'A ficha pré-computada deste território segue abaixo.' : 'Os agregados de 28/11 continuam no ranking e nos módulos abaixo.'}</p>`;
      if (u) show(u);
    } finally { clearTimeout(timer); }
  };
  document.getElementById('vivo-go').onclick = investigarVivo;
  document.getElementById('vivo-q').addEventListener('keydown', e => { if (e.key === 'Enter') investigarVivo(); });
});
