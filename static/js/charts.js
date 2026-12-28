/* Shared zero-blue Chart.js configuration and builders */

window.RGCharts = (function () {
  const PALETTE = {
    pine: '#2f5d43',
    amber: '#c47b1c',
    crimson: '#9e2b2b',
    copper: '#b94a24',
    espresso: '#35302a',
    taupe: '#7e7467',
    grid: '#e6e0d4',
    ink: '#3d3832',
  };

  function isAvailable() {
    return typeof window.Chart !== 'undefined';
  }

  function colorForDecision(decision) {
    const val = (decision || '').toUpperCase();
    if (val === 'READY' || val === 'APPROVED') return PALETTE.pine;
    if (val === 'AT_RISK') return PALETTE.amber;
    if (val === 'BLOCKED' || val === 'REJECTED') return PALETTE.crimson;
    return PALETTE.taupe;
  }

  function createDoughnut(canvasId, labels, values, colors) {
    if (!isAvailable()) return null;
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;
    return new window.Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: labels,
        datasets: [
          {
            data: values,
            backgroundColor: colors,
            borderColor: '#ffffff',
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '64%',
        plugins: {
          legend: {
            position: 'bottom',
            labels: {
              color: PALETTE.ink,
              boxWidth: 12,
              padding: 14,
              font: { family: 'Plus Jakarta Sans', size: 12, weight: '600' },
            },
          },
        },
      },
    });
  }

  function createBar(canvasId, labels, values, colors, maxVal) {
    if (!isAvailable()) return null;
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;
    return new window.Chart(ctx, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [
          {
            label: 'Readiness %',
            data: values,
            backgroundColor: colors,
            borderRadius: 6,
            maxBarThickness: 42,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            beginAtZero: true,
            max: maxVal || 100,
            grid: { color: PALETTE.grid },
            ticks: { color: PALETTE.ink },
          },
          x: {
            grid: { display: false },
            ticks: { color: PALETTE.ink, font: { size: 11 } },
          },
        },
        plugins: {
          legend: { display: false },
        },
      },
    });
  }

  function createTrendLine(canvasId, labels, values) {
    if (!isAvailable()) return null;
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;
    return new window.Chart(ctx, {
      type: 'line',
      data: {
        labels: labels,
        datasets: [
          {
            label: 'Readiness Score (%)',
            data: values,
            borderColor: PALETTE.copper,
            backgroundColor: 'rgba(185, 74, 36, 0.14)',
            pointBackgroundColor: PALETTE.espresso,
            pointBorderColor: '#ffffff',
            pointRadius: 4,
            fill: true,
            tension: 0.28,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            beginAtZero: true,
            max: 100,
            grid: { color: PALETTE.grid },
            ticks: { color: PALETTE.ink },
          },
          x: {
            grid: { display: false },
            ticks: { color: PALETTE.ink, maxRotation: 20 },
          },
        },
        plugins: {
          legend: { display: false },
        },
      },
    });
  }

  return {
    PALETTE: PALETTE,
    colorForDecision: colorForDecision,
    createDoughnut: createDoughnut,
    createBar: createBar,
    createTrendLine: createTrendLine,
  };
})();
