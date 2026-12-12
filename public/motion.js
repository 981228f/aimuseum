(() => {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const hero = document.querySelector('.hero');
  if (hero) {
    const slides = [...hero.querySelectorAll('.slide')];
    const count = hero.querySelector('#count');
    const prev = hero.querySelector('#prev');
    const next = hero.querySelector('#next');
    let index = 0;
    let start;

    function move(step) {
      const outgoing = slides[index];
      const focus = outgoing.contains(document.activeElement) ? document.activeElement : null;
      index = (index + step + slides.length) % slides.length;
      const incoming = slides[index];
      hero.style.setProperty('--direction', step);
      hero.classList.add('has-moved');
      // Only one story is interactive, including when changing direction mid-transition.
      for (const slide of slides) {
        slide.classList.toggle('departing', slide === outgoing && !reduced.matches);
        slide.inert = slide.hidden = slide !== incoming;
      }
      count.textContent = String(index + 1).padStart(2, '0');
      if (focus) incoming.querySelector(focus.matches('.read') ? '.read' : 'h1 a').focus({preventScroll:true});
      if (!reduced.matches) count.animate?.([
        {opacity:.4, transform:`translateY(${step * 6}px)`},
        {opacity:1, transform:'none'}
      ], {duration:320, easing:'ease-out'});
    }

    prev.onclick = () => move(-1);
    next.onclick = () => move(1);
    document.addEventListener('keydown', event => {
      if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      if (!['ArrowLeft','ArrowRight'].includes(event.key)) return;
      if (!hero.contains(event.target) && event.target !== document.body) return;
      if (hero.getBoundingClientRect().bottom < 80 || document.querySelector('dialog[open]')) return;
      event.preventDefault();
      move(event.key === 'ArrowLeft' ? -1 : 1);
    });

    hero.addEventListener('touchstart', event => {
      start = event.touches.length === 1 && !event.target.closest('.controls') && event.touches[0];
    }, {passive:true});
    hero.addEventListener('touchcancel', () => { start = null; });
    hero.addEventListener('touchend', event => {
      if (!start) return;
      const end = event.changedTouches[0];
      const dx = end.clientX - start.clientX;
      const dy = end.clientY - start.clientY;
      start = null;
      if (Math.abs(dx) < Math.max(42, Math.abs(dy) * 1.5)) return;
      if (event.cancelable) event.preventDefault();
      move(dx < 0 ? 1 : -1);
    }, {passive:false});

    hero.addEventListener('pointermove', event => {
      if (reduced.matches || event.pointerType !== 'mouse') return;
      const box = hero.getBoundingClientRect();
      const x = Math.round((box.left + box.width / 2 - event.clientX) * .012);
      const y = Math.round((box.top + box.height / 2 - event.clientY) * .012);
      hero.style.setProperty('--offset', `${x}px ${y}px`);
    });
    hero.addEventListener('pointerleave', () => hero.style.removeProperty('--offset'));

    if ('IntersectionObserver' in window) {
      new IntersectionObserver(([entry]) => {
        hero.classList.toggle('offscreen', !entry.isIntersecting);
      }).observe(hero);
    }
  }

  // Start visible. A slow script or unsupported observer never gates access to a story.
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      let i = 0;
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        observer.unobserve(entry.target);
        if (reduced.matches || entry.boundingClientRect.top < 0) continue;
        entry.target.style.setProperty('--delay', Math.min(i++, 3) * 60 + 'ms');
        entry.target.classList.add('revealed');
      }
    });
    document.querySelectorAll('article, .following, .sources').forEach(el => observer.observe(el));
  }

  // Clear one-shot animations even if a filter or a motion preference interrupts them.
  for (const type of ['animationend', 'animationcancel']) {
    document.addEventListener(type, event => {
      if (event.animationName === 'depart') event.target.classList.remove('departing');
      if (event.animationName === 'lift') {
        event.target.classList.remove('revealed');
        event.target.style.removeProperty('--delay');
      }
    });
  }
})();
