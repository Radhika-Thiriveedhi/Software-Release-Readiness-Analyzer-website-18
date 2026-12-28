/* Custom Rule Builder live rule-preview sentence generator */

document.addEventListener('DOMContentLoaded', function () {
  const metricSel = document.getElementById('rgRuleMetric');
  const opSel = document.getElementById('rgRuleOperator');
  const threshInput = document.getElementById('rgRuleThreshold');
  const weightInput = document.getElementById('rgRuleWeight');
  const blockerCheck = document.getElementById('rgRuleBlocker');
  const previewBox = document.getElementById('rgRulePreviewText');

  if (!metricSel || !opSel || !threshInput || !previewBox) return;

  function refreshPreview() {
    const metricLabel = metricSel.options[metricSel.selectedIndex]
      ? metricSel.options[metricSel.selectedIndex].text
      : metricSel.value;
    const op = opSel.value;
    const thresh = threshInput.value || '0';
    const weight = weightInput ? (weightInput.value || '10') : '10';
    const isBlocker = blockerCheck && blockerCheck.checked;
    const mode = isBlocker ? 'HARD BLOCKER (prevents release)' : 'WARNING (lowers readiness score)';
    previewBox.textContent =
      mode + ': Require "' + metricLabel + '" ' + op + ' ' + thresh + ' (Weight: ' + weight + '%).';
  }

  [metricSel, opSel, threshInput, weightInput, blockerCheck].forEach(function (el) {
    if (el) {
      el.addEventListener('input', refreshPreview);
      el.addEventListener('change', refreshPreview);
    }
  });
  refreshPreview();
});
