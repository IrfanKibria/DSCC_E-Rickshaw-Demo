/* Small progressive enhancements. No external scripts or CDN dependencies. */
'use strict';
const navToggle = document.querySelector('.nav-toggle');
const sidebar = document.querySelector('#sidebar');
if (navToggle && sidebar) {
  navToggle.addEventListener('click', () => {
    const open = sidebar.classList.toggle('open');
    navToggle.setAttribute('aria-expanded', String(open));
  });
  sidebar.addEventListener('click', event => {
    if (event.target.closest('a')) {
      sidebar.classList.remove('open');
      navToggle.setAttribute('aria-expanded', 'false');
    }
  });
}
const navSearch = document.querySelector('#nav-search');
if (navSearch) navSearch.addEventListener('input', () => {
  const search = navSearch.value.trim().toLowerCase();
  document.querySelectorAll('.nav-group').forEach(group => {
    let found = false;
    group.querySelectorAll('a').forEach(link => {
      link.hidden = Boolean(search && !link.textContent.toLowerCase().includes(search));
      if (!link.hidden) found = true;
    });
    group.hidden = !found;
    if (search && found) group.open = true;
  });
});
document.querySelectorAll('.nav-group a[aria-current=page]').forEach(link => { link.closest('details').open = true; });
document.querySelectorAll('[data-print]').forEach(button => button.addEventListener('click', () => window.print()));
document.querySelectorAll('form[data-confirm]').forEach(form => form.addEventListener('submit', event => {
  if (!window.confirm(form.dataset.confirm)) event.preventDefault();
}));
