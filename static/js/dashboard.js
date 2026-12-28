/* Dashboard chart initialization */

document.addEventListener('DOMContentLoaded', function () {
  const statusCanvas = document.getElementById('rgStatusDoughnut');
  const scoreCanvas = document.getElementById('rgReleaseScoresBar');
  const historyCanvas = document.getElementById('rgHistoryTrendLine');
  if (!statusCanvas && !scoreCanvas && !historyCanvas) return;

  fetch('/dashboard/api/metrics')
    .then(function (resp) { return resp.json(); })
    .then(function (data) {
      if (statusCanvas) {
        const sc = data.status_counts || {};
        window.RGCharts.createDoughnut(
          'rgStatusDoughnut',
          ['Ready', 'At Risk', 'Blocked'],
          [sc.ready || 0, sc.at_risk || 0, sc.blocked || 0],
          [
            window.RGCharts.PALETTE.pine,
            window.RGCharts.PALETTE.amber,
            window.RGCharts.PALETTE.crimson,
          ]
        );
      }

      if (scoreCanvas) {
        const items = data.release_scores || [];
        window.RGCharts.createBar(
          'rgReleaseScoresBar',
          items.map(function (i) { return i.label; }),
          items.map(function (i) { return i.score; }),
          items.map(function (i) { return window.RGCharts.colorForDecision(i.decision); }),
          100
        );
      }

      if (historyCanvas) {
        const hist = data.history_series || [];
        window.RGCharts.createTrendLine(
          'rgHistoryTrendLine',
          hist.map(function (h) { return h.label; }),
          hist.map(function (h) { return h.score; })
        );
      }
    })
    .catch(function (err) {
      console.warn('Could not load dashboard metrics:', err);
    });
});
