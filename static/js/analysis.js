/* Readiness analysis charts and live non-destructive What-If Simulator */

document.addEventListener('DOMContentLoaded', function () {
  const domainCanvas = document.getElementById('rgDomainScoresChart');
  if (domainCanvas && window.rgDomainScores && window.RGCharts) {
    const ds = window.rgDomainScores;
    const labels = ['Requirements', 'Testing', 'Defects', 'Documentation', 'Dependencies'];
    const values = [
      ds.requirements || 0,
      ds.testing || 0,
      ds.bugs || 0,
      ds.documentation || 0,
      ds.dependencies || 0,
    ];
    const colors = values.map(function (v) {
      if (v >= 85) return window.RGCharts.PALETTE.pine;
      if (v >= 60) return window.RGCharts.PALETTE.amber;
      return window.RGCharts.PALETTE.crimson;
    });
    window.RGCharts.createBar('rgDomainScoresChart', labels, values, colors, 100);
  }

  const simForm = document.getElementById('rgWhatIfForm');
  const simOut = document.getElementById('rgSimResultBox');
  if (!simForm || !simOut) return;

  const releaseId = simForm.getAttribute('data-release-id');
  const checkboxes = simForm.querySelectorAll('input[type="checkbox"]');

  function runSimulation() {
    const payload = {};
    checkboxes.forEach(function (cb) {
      payload[cb.name] = cb.checked;
    });

    fetch('/analysis/' + releaseId + '/simulate', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRF-Token': window.RG.getCsrfToken(),
      },
      body: JSON.stringify(payload),
    })
      .then(function (resp) { return resp.json(); })
      .then(function (data) {
        if (data.error) return;
        const sim = data.simulated;
        const base = data.baseline;
        const scoreEl = document.getElementById('rgSimScore');
        const deltaEl = document.getElementById('rgSimDelta');
        const decEl = document.getElementById('rgSimDecision');
        const blkEl = document.getElementById('rgSimBlockers');
        const riskEl = document.getElementById('rgSimRisk');

        if (scoreEl) scoreEl.textContent = sim.readiness_score + '%';
        if (deltaEl) {
          const sign = data.score_delta >= 0 ? '+' : '';
          deltaEl.textContent = sign + data.score_delta + '% vs baseline (' + base.readiness_score + '%)';
        }
        if (decEl) {
          decEl.textContent = sim.decision;
          decEl.className = 'rg-badge ' + (
            sim.decision === 'READY'
              ? 'rg-badge-ready'
              : (sim.decision === 'AT_RISK' ? 'rg-badge-risk' : 'rg-badge-blocked')
          );
        }
        if (blkEl) blkEl.textContent = sim.blocker_count + ' active blocker(s)';
        if (riskEl) riskEl.textContent = sim.risk_level + ' (' + sim.risk_score + '/100)';
      })
      .catch(function (err) {
        console.warn('Simulation failed:', err);
      });
  }

  checkboxes.forEach(function (cb) {
    cb.addEventListener('change', runSimulation);
  });
});
