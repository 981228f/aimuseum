const $ = selector => document.querySelector(selector);
const all = selector => [...document.querySelectorAll(selector)];
let timer;
function toast(message) {
  $('#toast').textContent = message;
  clearTimeout(timer);
  timer = setTimeout(() => $('#toast').textContent = '', 2400);
}
let saved = new Set();
try { saved = new Set(JSON.parse(localStorage.aimuseum || '[]')); } catch {}
const params = new URLSearchParams(location.search);
const onlySaved = params.has('saved');
const input = $('.query input');
let limit = 9;
function normalize(text) {
  return text.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase();
}
function words(text) {
  return normalize(text).trim().split(/\s+/);
}
function refresh() {
  for (const button of all('[data-save]')) {
    const active = saved.has(button.dataset.save);
    button.classList.toggle('saved',active);
    button.setAttribute('aria-pressed', String(active));
    button.title = active ? 'Remove from saved' : 'Save discovery';
    button.setAttribute('aria-label',button.title);
  }
  if (!$('.cards')) return;
  const field = $('#field').value;
  const query = words(input?.value || '');
  let count = 0;
  for (const card of all('article')) {
    const match = (!onlySaved || saved.has(card.dataset.id)) &&
      (!field || field === card.dataset.field) && query.every(word => normalize(card.dataset.search).includes(word));
    card.hidden = !match || ++count > limit;
  }
  $('#more').hidden = count <= limit;
  $('#empty').hidden = count > 0;
  $('#empty').textContent = onlySaved && !saved.size ? 'No saved discoveries yet. Use the bookmark beside a story to keep it on this device.' : 'No discoveries match. Try another field or search.';
}
for (const button of all('[data-save]')) button.onclick = () => {
  const id = button.dataset.save;
  saved.has(id) ? saved.delete(id) : saved.add(id);
  try {
    localStorage.aimuseum = JSON.stringify([...saved]);
    toast(saved.has(id) ? 'Saved on this device' : 'Removed from saved');
  } catch { toast('Storage blocked. Saved for this page only.'); }
  refresh();
};
if ($('.cards')) {
  if (onlySaved) $('h2').textContent = 'Saved';
  if (input) {
    input.oninput = () => {limit = 9; refresh()};
    if (params.has('search')) input.focus();
  }
  $('#field').onchange = () => {limit = 9; refresh()};
  $('#more').onclick = () => {limit += 9; refresh()};
  for (const mode of ['grid','list']) $('#'+mode).onclick = () => {
    $('.cards').classList.toggle('rows',mode === 'list');
    for (const key of ['grid','list']) $('#'+key).setAttribute('aria-pressed',String(mode === key));
  };
}
if ($('#share')) $('#share').onclick = async () => {
  try {await navigator.clipboard.writeText(location.href);toast('Link copied')}
  catch {prompt('Copy this link', location.href)}
};
window.addEventListener('pageshow', () => {
  try {saved = new Set(JSON.parse(localStorage.aimuseum || '[]'))} catch {}
  refresh();
});
refresh();

const appearance = $('#appearance');
function showTheme() {
  appearance.setAttribute('aria-pressed', String(document.documentElement.dataset.theme === 'dark'));
}
appearance.onclick = () => {
  const mode = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = mode;
  try { localStorage.appearance = mode; } catch {}
  showTheme();
};
showTheme();

const finder = $('#finder');
const keyword = $('#keyword');
const matches = $('#matches');
let index;
function search() {
  const query = words(keyword.value);
  const results = index.filter(row => query.every(word => row.text.includes(word)));
  const label = document.createElement('small');
  label.textContent = !query[0] ? 'Recent discoveries' : results.length ? results.length + (results.length === 1 ? ' result' : ' results') : 'No matches. Try another search.';
  matches.replaceChildren(label);
  for (const row of results.slice(0, query[0] ? 50 : 5)) {
    const link = document.createElement('a');
    link.href = row.id + '.html';
    const img = new Image();
    img.src = row.art;
    img.alt = '';
    const text = document.createElement('span');
    text.textContent = row.title;
    const field = document.createElement('small');
    field.textContent = row.category;
    text.prepend(field);
    link.append(img, text);
    matches.append(link);
  }
  matches.scrollTop = 0;
}
async function openSearch() {
  if (finder.open) return;
  keyword.value = '';
  finder.showModal();
  keyword.focus();
  if (!index) {
    matches.textContent = 'Searching…';
    try {
      const response = await fetch('search.json?edition='+document.body.dataset.edition);
      if (!response.ok) throw Error();
      index = (await response.json()).map(row => ({
        ...row, text: normalize(row.terms)
      }));
    } catch {
      finder.close();
      location.assign('archive.html?search');
      return;
    }
  }
  search();
}
$('#find').onclick = event => {
  if (!event.ctrlKey && !event.metaKey && !event.shiftKey) {
    event.preventDefault();
    openSearch();
  }
};
keyword.oninput = () => { if (index) search(); };
finder.onclick = event => { if (event.target === finder) finder.close(); };
finder.onkeydown = event => {
  if (event.key === 'Enter' && event.target === keyword) {
    event.preventDefault();
    matches.querySelector('a')?.click();
  }
  if (['ArrowDown','ArrowUp'].includes(event.key)) {
    event.preventDefault();
    const items = [keyword, ...matches.querySelectorAll('a')];
    const pos = items.indexOf(document.activeElement);
    items[(pos + (event.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length].focus();
  }
};
document.addEventListener('keydown', event => {
  if ((event.key === '/' && !event.target.closest('input,textarea,[contenteditable]')) ||
      ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k')) {
    event.preventDefault();
    openSearch();
  }
});
window.addEventListener('pagehide', () => finder.close());
const progress = $('.reading-progress');
if (progress) {
  const track = () => {
    const distance = $('.sources').getBoundingClientRect().bottom + scrollY - innerHeight;
    progress.style.transform = 'scaleX(' + Math.min(1, scrollY / Math.max(1, distance)) + ')';
  };
  addEventListener('scroll',track,{passive:true});
  addEventListener('resize',track);
  track();
}

// Carry the selected plate into the article without delaying navigation.
const motionOK = !matchMedia('(prefers-reduced-motion: reduce)').matches;
if (motionOK) {
  for (const link of all('article>a')) {
    link.addEventListener('click',event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      const box = link.querySelector('img').getBoundingClientRect();
      try { sessionStorage.plate = JSON.stringify({href:link.href, time:Date.now(),
        left:box.left, top:box.top, width:box.width, height:box.height}); } catch {}
    });
  }
  const image = $('.story figure img');
  if (image) {
    let from;
    try {
      from = JSON.parse(sessionStorage.plate || 'null');
      sessionStorage.removeItem('plate');
    } catch {}
    if (from && from.href === location.href && Date.now() - from.time < 2200) {
      const to = image.getBoundingClientRect();
      const dx = from.left - to.left;
      const dy = from.top - to.top;
      if (to.width && to.height && image.animate) image.animate([
        {transformOrigin:'0 0', transform:'translate('+dx+'px,'+dy+'px) scale('+
          from.width/to.width+','+from.height/to.height+')', opacity:.65},
        {transformOrigin:'0 0', transform:'none', opacity:1}
      ], {duration:475, easing:'cubic-bezier(.22,.68,.24,1)'});
    }
  }
}
