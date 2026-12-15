// Set the saved theme before the stylesheet paints.
try {
  const saved = localStorage.getItem('news-theme');
  document.documentElement.dataset.theme = saved === 'dark' || saved === 'light'
    ? saved
    : (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
} catch {
  document.documentElement.dataset.theme = 'light';
}
