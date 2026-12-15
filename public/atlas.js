// Both the cover and full Atlas share one renderer and the same editorial data.
(() => {
  const el = selector => document.querySelector(selector);
  const root = el('.exhibit');
  const full = root.classList.contains('whole');
  const records = JSON.parse(el('#exhibits').textContent);
  const canvas = el('#sculpture');
  const stage = el('.stage');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const time = el('#time');
  const format = new Intl.DateTimeFormat('en-US', {month:'short',day:'numeric',year:'numeric',timeZone:'UTC'});
  let current = -1, stopped = reduced.matches, onscreen = true, timer, engine;
  let audio, bus, sound = false, lastNote = 0;
  const initial = () => Math.max(0, records.findIndex(s => s.id === (full && location.hash ? location.hash.slice(1) : el('#exhibits').dataset.lead)));
  // A sparse, quiet synthesized chord. No sound or audio context until requested.
  function ring() {
    if (!sound || document.hidden || performance.now()-lastNote < 150) return;
    lastNote = performance.now();
    const notes = [0,2,4,7,9,12,14,16,19];
    const hash = [...records[current].category].reduce((n,c) => n+c.charCodeAt(0),0);
    [0,2,4].forEach((step,i) => {
      const voice = audio.createOscillator(), gain = audio.createGain();
      const start = audio.currentTime + i*.18;
      voice.frequency.value = 146.83 * 2**(notes[hash%5+step]/12);
      gain.gain.setValueAtTime(.00001,start);
      gain.gain.exponentialRampToValueAtTime(.052/(i+1),start+.24);
      gain.gain.exponentialRampToValueAtTime(.00001,start+4.8);
      voice.connect(gain).connect(bus);
      voice.start(start);
      voice.stop(start+5);
      voice.onended = () => {voice.disconnect(); gain.disconnect()};
    });
  }
  el('#sound').onclick = async () => {
    try {
      if (!audio) {
        audio = new AudioContext();
        bus = audio.createGain();
        bus.connect(audio.destination);
      }
      await audio.resume();
      sound = !sound;
      bus.gain.setTargetAtTime(sound ? 1 : 0, audio.currentTime, .025);
      el('#sound').setAttribute('aria-pressed',String(sound));
      el('#sound').title = sound ? 'Mute sounds' : 'Turn sound on';
      ring();
    } catch { toast('Audio unavailable in this browser'); }
  };

  // One tick per discovery. The precise date is exposed to screen readers too.
  const ticks = [];
  if (full) {
    const lines = el('.lines');
    let year = '';
    for (const record of records) {
      const tick = document.createElement('i');
      if (year !== record.date.slice(0,4)) {
        year = record.date.slice(0,4);
        tick.className = 'change';
      }
      lines.append(tick);
      ticks.push(tick);
    }
    let scrub;
    time.addEventListener('input', () => {
      cancelAnimationFrame(scrub);
      scrub = requestAnimationFrame(() => select(Number(time.value)));
    });
    el('#random').onclick = () => select(current+1+Math.floor(Math.random()*(records.length-1)));
    el('#tour').onclick = () => {
      if (timer) return stopTour();
      timer = setInterval(() => {if (!document.hidden && !el('dialog[open]')) select(current+1,true)}, 10500);
      el('#tour span').textContent = 'Stop tour';
      el('#tour').title = 'Stop tour';
      el('#tour').classList.add('playing');
      select(current+1,true);
    };
    function jumpToHash() {select(initial());}
    addEventListener('hashchange',jumpToHash);
  }
  function stopTour() {
    if (!timer) return;
    clearInterval(timer);
    timer = null;
    el('#tour span').textContent = 'Play tour';
    el('#tour').title = 'Play a guided tour';
    el('#tour').classList.remove('playing');
  }
  function setCopySize(node, story) {
    node.classList.toggle('long', story.title.length > 34);
    node.classList.toggle('very-long', story.title.length > 73);
  }

  // Reserve the tallest title and summary at this width. Measure in a single
  // layout pass, never while the reader is stepping through discoveries.
  const facts = el('.facts');
  let measuredWidth;
  function reserveSpace() {
    const width = facts.getBoundingClientRect().width;
    if (!width) return;
    measuredWidth = width;
    const probe = document.createElement('div');
    probe.className = 'facts';
    probe.style.cssText = 'position:absolute;visibility:hidden;inset:0 auto auto 0;contain:strict';
    probe.style.width = width + 'px';
    probe.inert = true;
    for (const story of records) {
      const item = document.createElement('div');
      setCopySize(item,story);
      const title = document.createElement('h1');
      const summary = document.createElement('p');
      title.textContent = story.title;
      summary.textContent = story.summary;
      item.append(title,summary);
      probe.append(item);
    }
    facts.parentNode.append(probe);
    const tallest = selector => Math.ceil(Math.max(...Array.from(
      probe.querySelectorAll(selector), node => node.getBoundingClientRect().height)));
    const titleHeight = tallest('h1');
    const summaryHeight = tallest('p');
    probe.remove();
    facts.style.setProperty('--title-height', titleHeight+'px');
    facts.style.setProperty('--summary-height', summaryHeight+'px');
  }
  reserveSpace();
  document.fonts.ready.then(reserveSpace);
  if ('ResizeObserver' in window) {
    new ResizeObserver(([entry]) => {
      if (entry.contentRect.width !== measuredWidth) reserveSpace();
    }).observe(facts);
  }
  addEventListener('resize', reserveSpace);
  function select(index, auto=false) {
    if (!auto) stopTour();
    const next = (index + records.length) % records.length;
    if (next === current) return;
    const previous = current;
    current = next;
    const story = records[current];
    const day = format.format(new Date(story.date));
    el('#heading').textContent = story.title;
    el('#heading').href = el('.exhibit .read').href = story.id+'.html';
    el('#discipline').textContent = story.category;
    el('#when').textContent = day;
    el('#when').dateTime = story.date;
    el('#dek').textContent = story.summary;
    el('#count').textContent = String(current+1).padStart(2,'0');
    setCopySize(facts, story);
    if (full) {
      time.value = current;
      time.setAttribute('aria-valuetext',day+' · '+story.title);
      ticks[previous]?.classList.remove('active');
      ticks[current].classList.add('active');
      el('#year').textContent = day;
      document.title = story.title + ' · Discovery Atlas';
      history.replaceState(null,'','#'+story.id);
    } else {
      el('.atlas-go').href = 'atlas.html#'+story.id;
    }
    if (engine) engine.show(story);
    else {
      const art = document.querySelector('article[data-id="'+story.id+'"] img');
      canvas.style.backgroundImage = 'url("'+(art?.getAttribute('src')||story.art)+'")';
    }
    if (!stopped && previous !== -1 && !reduced.matches) {
      facts.animate([{opacity:.35},{opacity:1}],
        {duration:490,easing:'cubic-bezier(.16,.76,.2,1)'});
    }
    ring();
  }
  el('#prev').onclick = () => select(current-1);
  el('#next').onclick = () => select(current+1);
  function syncMotion() {
    engine?.pause(stopped || document.hidden || !onscreen);
    root.classList.toggle('still',stopped);
    const button = el('#still');
    button.title = stopped ? 'Resume motion' : 'Pause motion';
    button.setAttribute('aria-label',button.title);
    button.querySelector('path').setAttribute('d',stopped ? 'M6 3l14 9L6 21Z' : 'M8 5v14M16 5v14');
  }
  el('#still').onclick = () => {stopped=!stopped;syncMotion();if(stopped)stopTour()};
  reduced.onchange = () => {stopped=reduced.matches;syncMotion()};
  document.addEventListener('visibilitychange',syncMotion);
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry])=>{onscreen=entry.isIntersecting;syncMotion()}).observe(stage);
  }
  addEventListener('pagehide',()=>{stopTour();engine?.pause(true);audio?.suspend()});
  addEventListener('pageshow',()=>{syncMotion();if(sound)audio?.resume()});
  document.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.defaultPrevented || el('dialog[open]')) return;
    if (event.target.closest('input,textarea,select,[contenteditable]')) return;
    if (full && event.key === 'Escape') {location.href='./';return}
    if (!onscreen || (!full && event.target !== document.body && !root.contains(event.target))) return;
    if (event.key === 'ArrowLeft') select(current-1);
    else if (event.key === 'ArrowRight') select(current+1);
    else if (event.key === '+' || event.key === '=') engine?.zoom(1.18);
    else if (event.key === '-') engine?.zoom(1/1.18);
    else if (event.target === canvas && event.key === 'ArrowUp') engine?.rotate(0,-45);
    else if (event.target === canvas && event.key === 'ArrowDown') engine?.rotate(0,45);
    else return;
    event.preventDefault();
  });
  if (full) {
    el('#zoomin').onclick = () => engine?.zoom(1.18);
    el('#zoomout').onclick = () => engine?.zoom(1/1.18);
  }
  const pointers = new Map();
  const distance = () => {
    const [a,b] = [...pointers.values()];
    return Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY);
  };
  canvas.onpointerdown = e => {
    canvas.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId,e);
    root.classList.add('touched');
  };
  canvas.onpointermove = e => {
    const old = pointers.get(e.pointerId);
    if (!old) return;
    const before = pointers.size === 2 ? distance() : 0;
    pointers.set(e.pointerId,e);
    if (before) engine?.zoom(distance()/before);
    else engine?.rotate(e.clientX-old.clientX,e.clientY-old.clientY);
  };
  canvas.onlostpointercapture = e => pointers.delete(e.pointerId);
  let start;
  stage.addEventListener('touchstart',e => {
    start = e.touches.length===1 && !e.target.closest('canvas,button,a') && e.touches[0];
  },{passive:true});
  stage.addEventListener('touchend',e => {
    if(!start)return;
    const end = e.changedTouches[0], dx = end.clientX-start.clientX;
    if (Math.abs(dx)>Math.max(52,1.6*Math.abs(end.clientY-start.clientY))) select(current+(dx<0?1:-1));
    start=null;
  },{passive:true});

  // Export the actual orientation and zoom selected by the visitor.
  async function poster() {
    const btn = el('#print');
    btn.disabled = true;
    try {
      await document.fonts.ready;
      const story = records[current];
      const sheet = document.createElement('canvas');
      sheet.width = 1440;
      sheet.height = 1800;
      const ctx = sheet.getContext('2d');
      ctx.fillStyle='#08090b';
      ctx.fillRect(0,0,1440,1800);
      ctx.drawImage(el('#sky'),0,150,1440,1000);
      const scale = Math.min(1400/canvas.width, 1020/canvas.height);
      const w = canvas.width*scale, h = canvas.height*scale;
      engine.capture(ctx,720-w/2,660-h/2,w,h);
      ctx.fillStyle='#fafafa';
      ctx.font='650 56px Inter, sans-serif';
      ctx.letterSpacing='-3px';
      ctx.fillText('AImuseum',90,112);
      ctx.letterSpacing='3px';
      ctx.font='500 23px Inter, sans-serif';
      ctx.textAlign='right';
      ctx.fillText('DISCOVERY ATLAS',1350,104);
      ctx.textAlign='left';
      ctx.fillText(story.category.toUpperCase()+'    /    '+format.format(new Date(story.date)).toUpperCase(),90,1230);
      ctx.letterSpacing='0px';
      let lines, size=128;
      do {
        ctx.font=size+'px SerifDisplay, Georgia, serif';
        lines=[''];
        for (const word of story.title.split(' ')) {
          const test = (lines.at(-1)+' '+word).trim();
          if (lines.at(-1) && ctx.measureText(test).width>(story.title.length<36?1040:1250)) lines.push(word);
          else lines[lines.length-1] = test;
        }
        if (size*lines.length<=345) break;
        size -= 3;
      } while(size>45);
      lines.forEach((line,i)=>ctx.fillText(line,85,1275+size*(i+.87),1260));
      ctx.fillStyle='#606166';
      for (const y of [158,1653]) ctx.fillRect(90,y,1260,2);
      ctx.fillStyle='#dfdfe3';
      ctx.font='500 24px Inter, sans-serif';
      ctx.fillText(location.host+location.pathname.replace(/atlas\.html$/,''),90,1729,800);
      ctx.textAlign='right';
      ctx.fillText('ARTIST’S INTERPRETATION',1350,1729);
      const file = await new Promise(resolve=>sheet.toBlob(resolve,'image/png'));
      if (!file) throw Error();
      const link = document.createElement('a');
      link.href=URL.createObjectURL(file);
      link.download='aimuseum-'+story.id+'.png';
      link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),60000);
    } catch {toast('Poster unavailable in this browser')}
    finally {btn.disabled=false}
  }
  if (full) el('#print').onclick = poster;

  function sky() {
    const bg = el('#sky'), ctx = bg.getContext('2d');
    bg.width = stage.clientWidth * 1.5;
    bg.height = stage.clientHeight * 1.5;
    let n = 593;
    function rand() {n=n*16807%2147483647;return n/2147483647}
    for(let j=0;j<bg.width*bg.height/1800;j++){
      const x=rand()*bg.width,y=rand()*bg.height,r=rand()**5*1.4+.48;
      ctx.fillStyle='rgba(225,238,255,'+((.12+rand()*.6)*(x/bg.width*.75+.25))+')';
      ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();
    }
  }
  sky();
  if ('ResizeObserver' in window) new ResizeObserver(sky).observe(stage);
  try {engine = window.createSculpture(canvas)} catch {
    root.classList.add('static-art');
    engine=null;
    canvas.style.background = 'url(' + records[initial()].art + ') center / cover';
  }
  select(initial());
  syncMotion();
})();
