(() => {
  'use strict';
  const dialog = document.querySelector('#sample-dialog');
  if (!dialog) return;
  const title = dialog.querySelector('#sample-title');
  const pages = [...dialog.querySelectorAll('[data-page]')];
  const headings = {http: 'HTTP Status Codes', git: 'Git & GitHub', combo: 'Developer Essentials Combo'};
  let opener;
  document.querySelectorAll('[data-sample]').forEach(button => {
    button.addEventListener('click', () => {
      const key = button.dataset.sample;
      if (!Object.hasOwn(headings, key)) return;
      opener = button;
      title.textContent = headings[key];
      pages.forEach(page => { page.hidden = key !== 'combo' && page.dataset.page !== key; });
      dialog.showModal();
      dialog.scrollTop = 0;
    });
  });
  dialog.querySelector('.sample-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });
  dialog.addEventListener('close', () => { if (opener) opener.focus(); });
})();
