for (const example of document.querySelectorAll('.http-example')) {
  const button = example.querySelector('.http-copy-code');
  const code = example.querySelector('pre code');
  const status = example.querySelector('.http-copy-status');
  if (!button || !code || !status || !navigator.clipboard?.writeText) continue;
  button.hidden = false;
  let reset;
  button.addEventListener('click', async () => {
    clearTimeout(reset);
    status.textContent = '';
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = 'Copied!';
      status.textContent = 'API example copied.';
    } catch {
      button.textContent = 'Try again';
      status.textContent = 'Could not copy. Try again or select the code to copy it manually.';
    }
    reset = setTimeout(() => { button.textContent = 'Copy code'; }, 1800);
  });
}
