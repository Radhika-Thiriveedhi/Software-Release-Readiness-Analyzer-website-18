/* Release comparison and release overview chart helpers */

document.addEventListener('DOMContentLoaded', function () {
  if (window.RG && window.RG.filterTable) {
    window.RG.filterTable('rgReleaseSearch', 'rgReleasesTable');
  }

  const histCanvas = document.getElementById('rgReleaseHistoryChart');
  if (histCanvas && window.rgReleaseHistoryData && window.RGCharts) {
    const series = window.rgReleaseHistoryData;
    window.RGCharts.createTrendLine(
      'rgReleaseHistoryChart',
      series.map(function (item) { return item.label; }),
      series.map(function (item) { return item.score; })
    );
  }
});
