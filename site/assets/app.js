'use strict';
const root = document.documentElement;
const toggle = document.getElementById('theme-toggle');
const savedTheme = (() => { try { return localStorage.getItem('learning-lab-theme'); } catch { return null; } })();
root.dataset.theme = savedTheme === 'light' ? 'light' : 'dark';
function refreshThemeButton() {
  const dark = root.dataset.theme === 'dark';
  toggle.querySelector('.theme-symbol').textContent = dark ? '\u263e' : '\u2600';
  toggle.querySelector('.theme-label').textContent = dark ? 'Dark' : 'Light';
  // The name starts with the visible word (Dark or Light), so speech users can say what they see (WCAG 2.5.3).
  const name = dark ? 'Dark theme: switch to light' : 'Light theme: switch to dark';
  toggle.setAttribute('aria-label', name);
  toggle.setAttribute('title', name);
  toggle.setAttribute('aria-pressed', String(dark));
}
refreshThemeButton();
toggle.addEventListener('click', () => {
  root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
  try { localStorage.setItem('learning-lab-theme',root.dataset.theme); } catch {}
  refreshThemeButton();
});
const input = document.getElementById('resource-search');
const chips = [...document.querySelectorAll('[data-filter]')];
const cards = [...document.querySelectorAll('.resource-card')];
const groups = [...document.querySelectorAll('[data-category-group]')];
const counter = document.getElementById('resource-counter');
const empty = document.getElementById('empty-resources');
let category = 'all';
function updateResources() {
  const q = input.value.trim().toLocaleLowerCase();
  let visibleCount = 0;
  cards.forEach(card => {
    const matches = (category === 'all' || card.dataset.category === category) && (!q || card.dataset.search.includes(q));
    card.hidden = !matches;
    if (matches) visibleCount++;
  });
  groups.forEach(group => { group.hidden = !group.querySelector('.resource-card:not([hidden])'); });
  counter.textContent = `${visibleCount} resource${visibleCount === 1 ? '' : 's'}`;
  empty.hidden = visibleCount !== 0;
}
chips.forEach(chip => chip.addEventListener('click', () => {
  category = chip.dataset.filter;
  chips.forEach(c => { const active = c === chip; c.classList.toggle('is-active', active); c.setAttribute('aria-pressed', String(active)); });
  updateResources();
}));
input?.addEventListener('input', updateResources);
const libraryInput = document.getElementById('library-search');
const libraryChips = [...document.querySelectorAll('[data-library-filter]')];
const libraryItems = [...document.querySelectorAll('.library-item')];
const libraryGroups = [...document.querySelectorAll('[data-library-group]')];
const libraryCounter = document.getElementById('library-counter');
const libraryEmpty = document.getElementById('empty-library');
let libraryCourse = 'all';
function updateLibrary() {
  const q = libraryInput.value.trim().toLocaleLowerCase();
  const filtering = Boolean(q) || libraryCourse !== 'all';
  let visibleCount = 0;
  libraryItems.forEach(item => {
    const matches = (libraryCourse === 'all' || item.dataset.courses.split(' ').includes(libraryCourse)) && (!q || item.dataset.search.includes(q));
    item.hidden = !matches;
    if (matches) visibleCount++;
  });
  libraryGroups.forEach(group => {
    const shown = group.querySelectorAll('.library-item:not([hidden])').length;
    group.hidden = shown === 0;
    group.querySelector('.library-count').textContent = String(shown);
    if (filtering) group.open = shown > 0;
  });
  libraryCounter.textContent = `${visibleCount} source${visibleCount === 1 ? '' : 's'}`;
  libraryEmpty.hidden = visibleCount !== 0;
}
libraryChips.forEach(chip => chip.addEventListener('click', () => {
  libraryCourse = chip.dataset.libraryFilter;
  libraryChips.forEach(c => { const active = c === chip; c.classList.toggle('is-active', active); c.setAttribute('aria-pressed', String(active)); });
  updateLibrary();
}));
libraryInput?.addEventListener('input', updateLibrary);
// Sections that moved to their own pages: keep old homepage links working.
const movedSections = { '#resources': './resources.html', '#open-library': './open-library.html', '#about': './about.html', '#math': './math/' };
if (movedSections[location.hash] && !document.getElementById(location.hash.slice(1))) location.replace(movedSections[location.hash]);
