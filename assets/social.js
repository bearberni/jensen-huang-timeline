(() => {
  'use strict';
  const chart = document.querySelector('#social-engagement');
  if (!chart) return;
  const tabs = [...chart.querySelectorAll('[data-engagement-tab]')];
  const panels = [...chart.querySelectorAll('[data-engagement-panel]')];
  const status = chart.querySelector('#engagementStatus');
  const topButton = document.querySelector('#backTop');
  if (topButton) {
    new IntersectionObserver(entries => {
      topButton.classList.toggle('is-over-engagement', entries[0].isIntersecting);
    }).observe(chart);
  }

  function selectMetric(metric, focus = false) {
    tabs.forEach(tab => {
      const selected = tab.dataset.engagementTab === metric;
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected ? 0 : -1;
      if (selected && focus) tab.focus();
    });
    panels.forEach(panel => {
      const selected = panel.dataset.engagementPanel === metric;
      panel.hidden = !selected;
      panel.classList.toggle('is-active', selected);
      if (selected) status.textContent = panel.dataset.status;
    });
  }

  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => selectMetric(tab.dataset.engagementTab));
    tab.addEventListener('keydown', event => {
      let next;
      if (event.key === 'ArrowRight') next = (index + 1) % tabs.length;
      else if (event.key === 'ArrowLeft') next = (index + tabs.length - 1) % tabs.length;
      else if (event.key === 'Home') next = 0;
      else if (event.key === 'End') next = tabs.length - 1;
      else return;
      event.preventDefault();
      selectMetric(tabs[next].dataset.engagementTab, true);
    });
  });

  chart.querySelectorAll('[data-engagement-expand]').forEach(button => {
    button.addEventListener('click', () => {
      const panel = button.closest('[data-engagement-panel]');
      const expanded = panel.classList.toggle('is-expanded');
      button.setAttribute('aria-expanded', String(expanded));
      button.textContent = expanded ? '收起' : `展开全部 ${panel.dataset.count} 条`;
    });
  });

  selectMetric(tabs.find(tab => tab.getAttribute('aria-selected') === 'true').dataset.engagementTab);
})();
