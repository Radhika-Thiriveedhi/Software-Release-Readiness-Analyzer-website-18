/* Test suite search and Chart.js suite distribution */

document.addEventListener('DOMContentLoaded', function () {
  if (window.RG && window.RG.filterTable) {
    window.RG.filterTable('rgTestSearch', 'rgTestTable');
  }

  const suiteCanvas = document.getElementById('rgTestSuiteChart');
  if (suiteCanvas && window.rgTestSummaryStats && window.RGCharts) {
    const s = window.rgTestSummaryStats;
    window.RGCharts.createDoughnut(
      'rgTestSuiteChart',
      ['Passed', 'Failed', 'Pending', 'Blocked', 'Skipped'],
      [s.passed || 0, s.failed_count || 0, s.pending_count || 0, s.blocked_count || 0, s.skipped || 0],
      [
        window.RGCharts.PALETTE.pine,
        window.RGCharts.PALETTE.crimson,
        window.RGCharts.PALETTE.amber,
        window.RGCharts.PALETTE.copper,
        window.RGCharts.PALETTE.taupe,
      ]
    );
  }
});
