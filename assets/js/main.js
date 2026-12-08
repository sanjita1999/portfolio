// Shared behaviour for every page: theme toggle, mobile menu,
// sticky-nav border, reveal-on-scroll, project filter, case-study TOC.

(function () {
  const root = document.documentElement;
  root.classList.add('js');

    const saved = localStorage.getItem('theme');
  // Dark is the default look; a saved choice from the toggle wins.
  root.dataset.theme = saved || 'dark';

  document.addEventListener('DOMContentLoaded', () => {
    const toggle = document.querySelector('.theme-toggle');
    if (toggle) {
      const sync = () => toggle.setAttribute('aria-label', root.dataset.theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme');
      sync();
      toggle.addEventListener('click', () => {
        root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
        localStorage.setItem('theme', root.dataset.theme);
        sync();
      });
    }

    // Mobile menu
    const menuBtn = document.querySelector('.menu-btn');
    const links = document.querySelector('.nav-links');
    if (menuBtn && links) {
      menuBtn.addEventListener('click', () => {
        const open = links.classList.toggle('open');
        menuBtn.setAttribute('aria-expanded', String(open));
      });
    }

    // Nav border once the page scrolls
    const nav = document.querySelector('.nav');
    const onScroll = () => nav && nav.classList.toggle('scrolled', window.scrollY > 8);
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });

    // Reveal on scroll
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { threshold: 0.12 });
    document.querySelectorAll('.reveal').forEach((el) => io.observe(el));

    // Project filter (projects.html)
    const filters = document.querySelectorAll('.filter');
    filters.forEach((btn) => {
      btn.addEventListener('click', () => {
        filters.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
        const want = btn.dataset.filter;
        document.querySelectorAll('[data-cat]').forEach((card) => {
          card.hidden = want !== 'all' && !card.dataset.cat.split(' ').includes(want);
        });
      });
    });

    // Case-study table of contents: highlight the section in view
    const tocLinks = document.querySelectorAll('.cs-toc a');
    if (tocLinks.length) {
      const map = new Map([...tocLinks].map((a) => [a.getAttribute('href').slice(1), a]));
      const spy = new IntersectionObserver((entries) => {
        entries.forEach((e) => {
          if (e.isIntersecting) {
            tocLinks.forEach((a) => a.classList.remove('active'));
            const a = map.get(e.target.id);
            if (a) a.classList.add('active');
          }
        });
      }, { rootMargin: '-30% 0px -60% 0px' });
      map.forEach((_, id) => { const s = document.getElementById(id); if (s) spy.observe(s); });
    }

    // Scroll progress bar along the top edge
    const bar = document.createElement('div');
    bar.className = 'progress';
    bar.setAttribute('aria-hidden', 'true');
    document.body.appendChild(bar);
    const onProgress = () => {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      bar.style.transform = 'scaleX(' + (max > 0 ? window.scrollY / max : 0) + ')';
    };
    onProgress();
    window.addEventListener('scroll', onProgress, { passive: true });
    window.addEventListener('resize', onProgress);

    // Count stats up from zero the first time they scroll into view
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const counters = [...document.querySelectorAll('.stat b')].map((el) => {
      const m = el.textContent.trim().match(/^(\D*)([\d,]+)(.*)$/);
      return m && { el, pre: m[1], n: parseInt(m[2].replace(/,/g, ''), 10), post: m[3] };
    }).filter(Boolean);
    if (counters.length && !still) {
      const run = (c) => {
        const t0 = performance.now(), dur = 1200;
        const step = (t) => {
          const k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 3);
          c.el.textContent = c.pre + Math.round(c.n * e).toLocaleString('en-US') + c.post;
          if (k < 1) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
      };
      const cio = new IntersectionObserver((entries) => {
        entries.forEach((e) => {
          if (!e.isIntersecting) return;
          const c = counters.find((x) => x.el === e.target);
          if (c) run(c);
          cio.unobserve(e.target);
        });
      }, { threshold: 0.6 });
      counters.forEach((c) => { c.el.textContent = c.pre + '0' + c.post; cio.observe(c.el); });
    }

    // Photo lightbox (conferences page): any <a data-lightbox="group" href="img">
    const shots = [...document.querySelectorAll('a[data-lightbox]')];
    if (shots.length) {
      const dlg = document.createElement('dialog');
      dlg.className = 'lightbox';
      dlg.innerHTML = '<figure><img alt=""><figcaption></figcaption></figure>'
        + '<button class="prev" type="button" aria-label="Previous photo">‹</button>'
        + '<button class="next" type="button" aria-label="Next photo">›</button>'
        + '<button class="close" type="button" aria-label="Close">✕</button>';
      document.body.appendChild(dlg);
      const img = dlg.querySelector('img'), cap = dlg.querySelector('figcaption');
      let list = [], at = 0;
      const show = (i) => {
        at = (i + list.length) % list.length;
        img.src = list[at].href; img.alt = list[at].dataset.caption || '';
        cap.textContent = (list[at].dataset.caption || '') + (list.length > 1 ? '  ·  ' + (at + 1) + ' / ' + list.length : '');
      };
      shots.forEach((a) => a.addEventListener('click', (e) => {
        e.preventDefault();
        list = shots.filter((x) => x.dataset.lightbox === a.dataset.lightbox);
        show(list.indexOf(a));
        dlg.showModal();
      }));
      dlg.querySelector('.prev').addEventListener('click', () => show(at - 1));
      dlg.querySelector('.next').addEventListener('click', () => show(at + 1));
      dlg.querySelector('.close').addEventListener('click', () => dlg.close());
      dlg.addEventListener('click', (e) => { if (e.target === dlg) dlg.close(); });
      dlg.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowLeft') show(at - 1);
        if (e.key === 'ArrowRight') show(at + 1);
      });
    }

    const year = document.getElementById('year');
    if (year) year.textContent = new Date().getFullYear();
  });
})();
