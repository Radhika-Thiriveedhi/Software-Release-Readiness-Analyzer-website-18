/* Projects directory search and filtering */

document.addEventListener('DOMContentLoaded', function () {
  const searchInput = document.getElementById('rgProjectSearch');
  const cards = document.querySelectorAll('.rg-project-card-item');
  if (!searchInput || !cards.length) return;

  searchInput.addEventListener('input', function () {
    const q = searchInput.value.trim().toLowerCase();
    cards.forEach(function (card) {
      card.style.display = card.textContent.toLowerCase().includes(q) ? '' : 'none';
    });
  });
});
