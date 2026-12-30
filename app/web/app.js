const el = id => document.getElementById(id);
function node(tag, value) {
  const item = document.createElement(tag);
  item.textContent = value;
  return item;
}
async function request(path, options = {}) {
  const res = await fetch('/api/v1/' + path, {cache: 'no-store', ...options});
  const data = await res.json();
  if (!res.ok) {
    const message = Array.isArray(data.detail) ? data.detail[0].msg : data.detail;
    throw new Error(message || 'Ошибка запроса');
  }
  return data;
}
for (const tab of ['analyze','moderate']) {
  el(tab).onclick = () => {
    el('rhymes').hidden = tab !== 'analyze';
    el('queue').hidden = tab !== 'moderate';
    for (const id of ['analyze','moderate']) el(id).setAttribute('aria-pressed', id === tab);
  };
}
el('calc').onsubmit = async event => {
  event.preventDefault();
  const out = el('result');
  const stress = id => el(id).value ? Number(el(id).value)-1 : null;
  out.textContent = 'Сравниваем…';
  try {
    const data = await request('rhymes/accuracy', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({left:el('left').value.trim().split(/\s+/), right:el('right').value.trim().split(/\s+/),
        left_stress:stress('ls'),right_stress:stress('rs'),method:el('method').value})
    });
    const tiles = node('div','');
    tiles.className = 'tiles';
    for (const step of data.alignment) {
      const tile = node('span',(step.left || '–')+'\n'+(step.right || '–'));
      if (step.operation !== 'match') tile.className = 'edit';
      tiles.append(tile);
    }
    out.replaceChildren(node('small','СХОДСТВО ОКОНЧАНИЙ'),node('big', data.accuracy_percent+'%'),
      node('div',data.stress_match ? 'Ударные гласные совпадают' : 'Разные ударные гласные'), tiles,
      node('div','Стоимость правок — '+data.edit_distance+' из '+data.normalization),
      node('small','Зелёный — совпадение, оранжевый — отличие, прочерк — пропуск.'));
  } catch(e) { out.textContent = e.message; }
};
el('saved').onsubmit = async event => {
  event.preventDefault();
  try {
    const r = await request('rhymes/'+encodeURIComponent(el('match').value.trim())+'/accuracy');
    el('record').textContent = r.word_1+' — '+r.word_2+' · '+(r.has_score ? r.accuracy_percent+'%' : 'Оценка отсутствует');
  } catch(e) { el('record').textContent = e.message; }
};
let version = 0;
const types = {dictionary_submission:'Новые слова',poem_submission:'Стихотворения',rhyme_disagreement:'Спорные рифмы'};
function reset() {
  version++;
  el('choice').textContent = el('items').textContent = '';
  el('pages').hidden = true;
}
async function load(offset) {
  reset();
  const id = version;
  const list = el('items');
  try {
    const data = await request('moderation/priorities?limit=10&offset='+offset+'&only_active='+el('active').checked,
      {headers:{Authorization:'Bearer '+el('token').value}});
    if (version !== id) return;
    list.append(node('b','Типов сообщений — '+data.total));
    for (const r of data.items) {
      const row = node('button','');
      row.className = 'row';
      row.append(node('b',types[r.task_type] || r.task_type), node('span','Приоритет '+(r.priority ?? 'не задан')),
        node('span','Ожидают '+r.pending_count),node('span','В работе '+r.in_progress_count));
      row.onclick = () => {
        for (const item of list.querySelectorAll('button')) item.setAttribute('aria-pressed',item===row);
        el('choice').textContent = r.task_type+' · '+r.config_id;
      };
      list.append(row);
    }
    el('pages').hidden = data.total<=10 && offset===0;
    el('prev').disabled = offset===0;
    el('next').disabled = offset+10>=data.total;
    el('prev').onclick = () => load(offset-10);
    el('next').onclick = () => load(offset+10);
  } catch(e) { if (version===id) list.textContent = e.message; }
}
el('logout').onclick = () => { el('access').reset(); reset(); };
el('token').oninput = reset;
el('active').onchange = () => { if(el('token').value) load(0); };
el('access').onsubmit = event => {event.preventDefault(); load(0);};
el('calc').requestSubmit();
