/* Bug list search and severity summary chart */

document.addEventListener('DOMContentLoaded', function () {
  if (window.RG && window.RG.filterTable) {
    window.RG.filterTable('rgBugSearch', 'rgBugTable');
  }
});
