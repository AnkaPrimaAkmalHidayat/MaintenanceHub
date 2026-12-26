const copy = document.getElementById('copy');
copy?.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(copy.dataset.link);
    copy.textContent = 'Tersalin';
    setTimeout(() => { copy.textContent = 'Salin tautan' }, 2000);
  } catch { window.prompt('Salin tautan berikut', copy.dataset.link); }
});
document.getElementById('print')?.addEventListener('click', () => window.print());
const issue = document.getElementById('issue');
issue?.addEventListener('change', () => {
  document.getElementById('note').required = issue.value === 'Masalah lain';
});
