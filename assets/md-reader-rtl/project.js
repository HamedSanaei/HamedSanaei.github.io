'use strict';

const tabs = [...document.querySelectorAll('.demo-tabs [role="tab"]')];
const tablist = document.querySelector('.demo-tabs');

function selectTab(selected, focus = false) {
  for (const tab of tabs) {
    const active = tab === selected;
    tab.setAttribute('aria-selected', String(active));
    tab.tabIndex = active ? 0 : -1;
    document.getElementById(tab.getAttribute('aria-controls')).hidden = !active;
  }
  if (focus) selected.focus();
}

for (const [index, tab] of tabs.entries()) {
  tab.addEventListener('click', () => selectTab(tab));
  tab.addEventListener('keydown', (event) => {
    const rtl = getComputedStyle(tablist).direction === 'rtl';
    const shortcuts = {
      ArrowLeft: (index + (rtl ? 1 : -1) + tabs.length) % tabs.length,
      ArrowRight: (index + (rtl ? -1 : 1) + tabs.length) % tabs.length,
      Home: 0,
      End: tabs.length - 1,
    };
    if (!Object.hasOwn(shortcuts, event.key)) return;
    event.preventDefault();
    selectTab(tabs[shortcuts[event.key]], true);
  });
}

if (tablist) {
  for (const tab of tabs) {
    const panel = document.getElementById(tab.getAttribute('aria-controls'));
    panel.setAttribute('role', 'tabpanel');
    panel.setAttribute('aria-labelledby', tab.id);
  }
  tablist.hidden = false;
}

const copy = document.querySelector('.copy');
const command = document.querySelector('#install-command');
const result = document.querySelector('#copy-result');
if (copy && navigator.clipboard?.writeText) {
  copy.hidden = false;
  const label = copy.textContent;
  let reset;
  copy.addEventListener('click', async () => {
    clearTimeout(reset);
    try {
      await navigator.clipboard.writeText(command.textContent);
      copy.textContent = result.textContent = copy.dataset.copied;
    } catch {
      const range = document.createRange();
      range.selectNodeContents(command);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      result.textContent = copy.dataset.unavailable;
    }
    reset = setTimeout(() => {
      copy.textContent = label;
      result.textContent = '';
    }, 1800);
  });
}
