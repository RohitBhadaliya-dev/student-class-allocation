// theme.js
(function(){
  const root = document.documentElement;
  const themeKey = 'site-theme';
  const btn = document.getElementById('btnThemeToggle');
  const btnToggleSidebar = document.getElementById('btnToggleSidebar');
  const sidebar = document.getElementById('sidebar');

  // apply saved theme or system preference
  function applyTheme(t){
    if (!t) {
      // system preference fallback
      t = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }
    root.setAttribute('data-theme', t);
    if (btn) {
      btn.querySelector('.theme-label').textContent = (t === 'dark') ? 'Light' : 'Dark';
      // swap icon
      btn.querySelector('i').className = t === 'dark' ? 'bi bi-sun-fill me-2' : 'bi bi-moon-fill me-2';
    }
  }

  // toggle
  function toggleTheme(){
    const cur = root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
    const next = (cur === 'dark') ? 'light' : 'dark';
    localStorage.setItem(themeKey, next);
    applyTheme(next);
  }

  // init
  const stored = localStorage.getItem(themeKey);
  applyTheme(stored);

  // attach button
  if (btn) btn.addEventListener('click', toggleTheme);

  // small-screen sidebar toggle
  if (btnToggleSidebar && sidebar) {
    btnToggleSidebar.addEventListener('click', function(e){
      e.preventDefault();
      sidebar.classList.toggle('show');
    });

    // hide sidebar when clicking outside on small screens
    document.addEventListener('click', (e) => {
      if (window.innerWidth <= 768) {
        if (!sidebar.contains(e.target) && !btnToggleSidebar.contains(e.target)) {
          sidebar.classList.remove('show');
        }
      }
    });
  }

  // close sidebar on navigation link click (mobile)
  document.querySelectorAll('#sidebar .nav-link').forEach(a => {
    a.addEventListener('click', () => {
      if (window.innerWidth <= 768 && sidebar) sidebar.classList.remove('show');
    });
  });
})();
