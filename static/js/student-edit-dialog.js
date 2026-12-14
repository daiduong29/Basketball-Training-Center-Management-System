(() => {
  const dialog = document.getElementById('student-edit-dialog');
  if (!dialog || typeof dialog.showModal !== 'function') return;

  const body = dialog.querySelector('.student-dialog__body');
  const message = dialog.querySelector('.student-dialog__message');
  let trigger;
  let pendingLoad;
  let saving = false;

  function showMessage(text) {
    message.textContent = text;
    message.hidden = !text;
  }

  document.addEventListener('click', async (event) => {
    const link = event.target.closest('[data-student-dialog]');
    if (!link || event.defaultPrevented || event.button !== 0 ||
        event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    trigger = link;
    body.replaceChildren();
    showMessage('Đang tải hồ sơ…');
    dialog.showModal();

    pendingLoad = new AbortController();
    const { signal } = pendingLoad;
    const url = new URL(link.href);
    url.searchParams.set('dialog', '1');
    try {
      const response = await fetch(url, { signal, cache: 'no-store' });
      if (!response.ok || response.redirected) throw new Error();
      const html = await response.text();
      if (signal.aborted) return;
      body.innerHTML = html;
      showMessage('');
      body.querySelector('input[name="name"]')?.focus();
    } catch {
      if (!signal.aborted) showMessage('Không tải được hồ sơ. Vui lòng thử lại.');
    }
  });

  dialog.addEventListener('click', (event) => {
    if (!saving && event.target.closest('[data-close-student-dialog]')) dialog.close();
  });

  dialog.addEventListener('cancel', (event) => {
    if (saving) event.preventDefault();
  });

  dialog.addEventListener('close', () => {
    pendingLoad?.abort();
    trigger?.focus();
  });

  dialog.addEventListener('submit', async (event) => {
    const form = event.target;
    if (!form.matches('.student-dialog__form')) return;
    event.preventDefault();
    if (saving) return;
    saving = true;
    const buttons = dialog.querySelectorAll('button');
    buttons.forEach((button) => { button.disabled = true; });
    showMessage('Đang lưu…');
    try {
      const response = await fetch(form.action, { method: 'POST', body: new FormData(form) });
      if (response.status === 204) {
        window.location.reload();
        return;
      }
      if (response.status !== 422) throw new Error();
      body.innerHTML = await response.text();
      showMessage('');
      body.querySelector(':invalid')?.focus();
    } catch {
      showMessage('Không lưu được thay đổi. Vui lòng thử lại.');
    } finally {
      saving = false;
      buttons.forEach((button) => { button.disabled = false; });
    }
  });
})();
