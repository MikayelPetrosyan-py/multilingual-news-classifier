const data = JSON.parse(document.querySelector('#locale-data').textContent);
const language = document.querySelector('#language');
const formLanguage = document.querySelector('#form-language');
const themeButton = document.querySelector('#theme-toggle');
const title = document.querySelector('#title');
const body = document.querySelector('#text');
const submit = document.querySelector('#submit');
let exampleIndex = 0;

function readPreference(key) {
  try { return localStorage.getItem(key); } catch { return null; }
}

function savePreference(key, value) {
  try { localStorage.setItem(key, value); } catch { /* Storage may be disabled. */ }
}

function setLanguage(code) {
  if (!data.strings[code]) code = 'en';
  const strings = data.strings[code];
  document.documentElement.lang = code;
  language.value = code;
  language.setAttribute('aria-label', strings.language);
  formLanguage.value = code;
  themeButton.setAttribute('aria-label', strings.theme);
  themeButton.title = strings.theme;
  document.querySelectorAll('[data-i18n]').forEach(element => {
    const key = element.dataset.i18n;
    if (strings[key]) {
      let value = strings[key];
      if (key === 'trial_left') value = value.replace('{count}', element.dataset.count || '0');
      if (key === 'account_active') value = value.replace('{email}', element.dataset.email || '');
      element.textContent = value;
    }
  });
  document.querySelectorAll('[data-placeholder]').forEach(element => {
    element.placeholder = strings[element.dataset.placeholder] || '';
  });
  document.querySelectorAll('[data-topic]').forEach(element => {
    const label = data.topics[code][element.dataset.topic];
    if (label) {
      element.textContent = label;
      const progress = element.closest('.score')?.querySelector('progress');
      if (progress) progress.setAttribute('aria-label', label);
    }
  });
}

const explicitLanguage = new URLSearchParams(location.search).has('lang');
setLanguage(explicitLanguage ? language.value : (readPreference('news-language') || language.value));

language.addEventListener('change', () => {
  setLanguage(language.value);
  savePreference('news-language', language.value);
});

themeButton.addEventListener('click', () => {
  const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = theme;
  savePreference('news-theme', theme);
});

document.querySelector('#example').addEventListener('click', () => {
  if ((title.value || body.value) && !window.confirm(
    {en: 'Replace the current text with an example?', ru: 'Заменить текущий текст примером?',
     hy: 'Փոխարինե՞լ ընթացիկ տեքստը օրինակով։'}[language.value]
  )) return;
  const examples = data.examples[language.value];
  [title.value, body.value] = examples[exampleIndex % examples.length];
  exampleIndex += 1;
  body.focus();
});

document.querySelector('#classify-form').addEventListener('submit', () => {
  submit.disabled = true;
  submit.querySelector('[data-i18n]').textContent = data.strings[language.value].loading;
});

window.addEventListener('pageshow', event => {
  if (event.persisted) {
    submit.disabled = false;
    setLanguage(language.value);
  }
});
