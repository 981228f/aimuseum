(() => {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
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
      if (event.animationName === 'lift') {
        event.target.classList.remove('revealed');
        event.target.style.removeProperty('--delay');
      }
    });
  }
})();
