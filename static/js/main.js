/* Global shell interaction, CSRF helpers, and table quick-search */

window.RG = window.RG || {};

window.RG.getCsrfToken = function () {
  const meta = document.querySelector('meta[name="csrf-token"]');
  return meta ? meta.getAttribute('content') : '';
};

window.RG.filterTable = function (inputId, tableId) {
  const input = document.getElementById(inputId);
  const table = document.getElementById(tableId);
  if (!input || !table) return;
  const rows = table.querySelectorAll('tbody tr');
  input.addEventListener('input', function () {
    const q = input.value.trim().toLowerCase();
    rows.forEach(function (row) {
      const text = row.textContent.toLowerCase();
      row.style.display = text.includes(q) ? '' : 'none';
    });
  });
};

document.addEventListener('DOMContentLoaded', function () {
  const sidebar = document.getElementById('rgSidebar');
  const backdrop = document.getElementById('rgDrawerBackdrop');
  const toggleBtn = document.getElementById('rgMobileMenuBtn');

  function closeDrawer() {
    if (sidebar) sidebar.classList.remove('open');
    if (backdrop) backdrop.classList.remove('open');
  }

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', function () {
      sidebar.classList.toggle('open');
      if (backdrop) backdrop.classList.toggle('open');
    });
  }

  if (backdrop) {
    backdrop.addEventListener('click', closeDrawer);
  }

  // Confirm destructive deletions cleanly
  document.querySelectorAll('[data-confirm]').forEach(function (el) {
    el.addEventListener('submit', function (e) {
      const msg = el.getAttribute('data-confirm') || 'Confirm this action?';
      if (!window.confirm(msg)) {
        e.preventDefault();
      }
    });
  });
});
