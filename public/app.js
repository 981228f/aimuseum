const $ = selector => document.querySelector(selector);
const all = selector => [...document.querySelectorAll(selector)];
let timer;
function toast(message) {
  $('#toast').textContent = message;
  clearTimeout(timer);
  timer = setTimeout(() => $('#toast').textContent = '', 2400);
}
if ($('.hero')) {
  const slides = all('.slide');
  let current = 0;
  function move(step) {
    current = (current + step + slides.length) % slides.length;
    slides.forEach((el, i) => el.hidden = i !== current);
    $('#count').textContent = String(current + 1).padStart(2, '0');
  }
  $('#next').onclick = () => move(1);
  $('#prev').onclick = () => move(-1);
}
let saved = new Set();
try { saved = new Set(JSON.parse(localStorage.aimuseum || '[]')); } catch {}
const params = new URLSearchParams(location.search);
const onlySaved = params.has('saved');
const input = $('input');
let limit = 9;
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
  const query = (input?.value || '').toLowerCase().trim();
  let count = 0;
  for (const card of all('article')) {
    const match = (!onlySaved || saved.has(card.dataset.id)) &&
      (!field || field === card.dataset.field) && card.dataset.search.toLowerCase().includes(query);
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
