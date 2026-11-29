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
});
