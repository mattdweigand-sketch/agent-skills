'use strict';
// Every handler skips elements a lesson removes.
document.querySelectorAll('button[data-group]').forEach(button => {
  button.addEventListener('click', () => {
    const group = button.dataset.group;
    document.querySelectorAll(`button[data-group="${group}"]`).forEach(other => {
      other.setAttribute('aria-pressed', String(other === button));
    });
    document.querySelectorAll(`[data-panel="${group}"]`).forEach(panel => {
      panel.hidden = panel.id !== button.dataset.target;
    });
  });
});
document.querySelector('#theme')?.addEventListener('click', event => {
  const light = document.documentElement.dataset.theme !== 'light';
  document.documentElement.dataset.theme = light ? 'light' : 'dark';
  event.currentTarget.textContent = light ? 'Use dark theme' : 'Use light theme';
});
