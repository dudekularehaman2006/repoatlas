/* Shared Header, Footer, and Rehaman Profile Loader for RepoAtlas */
(function () {
  var page = window.location.pathname === "/" ? "home" : window.location.pathname.replace(/^\//, "").split("/")[0];

  var headerMount = document.getElementById("headerMount");
  var footerMount = document.getElementById("footerMount");

  if (headerMount) {
    headerMount.innerHTML =
      '<header class="nexa-header">' +
      '  <div class="nexa-header-inner">' +
      '    <a href="/" class="brand-mark">' +
      '      <svg width="28" height="28" viewBox="0 0 32 32" fill="none">' +
      '        <circle cx="16" cy="16" r="14" stroke="#00d9ff" stroke-width="1.8"/>' +
      '        <path d="M11 21V11h6c2.2 0 3.5 1.1 3.5 3s-1.3 2.8-3.2 3l3.7 4h-2.8l-3.3-3.8H13.3V21H11zm2.3-5.6h3.4c1.2 0 1.8-.5 1.8-1.4s-.6-1.4-1.8-1.4h-3.4v2.8z" fill="#ffffff"/>' +
      '      </svg>' +
      '      <span>RepoAtlas</span>' +
      '    </a>' +
      '    <nav class="nexa-nav" aria-label="Primary">' +
      '      <a href="/" class="' + (page === "home" ? "active" : "") + '"><span class="dot"></span>Home</a>' +
      '      <a href="/studio" class="' + (page === "studio" ? "active" : "") + '"><span class="dot"></span>Studio</a>' +
      '      <a href="/architecture" class="' + (page === "architecture" ? "active" : "") + '"><span class="dot"></span>Architecture</a>' +
      '      <a href="/about" class="' + (page === "about" ? "active" : "") + '"><span class="dot"></span>About</a>' +
      '    </nav>' +
      '    <a href="/studio" class="header-cta">Launch Studio</a>' +
      '  </div>' +
      '</header>';
  }

  if (footerMount) {
    footerMount.innerHTML =
      '<footer class="nexa-footer">' +
      '  <div class="nexa-footer-inner">' +
      '    <div><strong style="color:#fff;">RepoAtlas</strong> &mdash; Automated Repository Documentation, AST Dependency Graph &amp; Ethical PDF Engine.</div>' +
      '    <div class="social-links" id="footerSocials"></div>' +
      '  </div>' +
      '</footer>';
  }

  fetch("/api/developer")
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (dev) {
      if (!dev) return;
      var saved = localStorage.getItem("repoatlas_dev_profile");
      if (saved) {
        try { dev = Object.assign({}, dev, JSON.parse(saved)); } catch (e) {}
      }
      var el = document.getElementById("footerSocials");
      if (!el) return;
      var items = [];
      if (dev.github_url) items.push('<a href="' + dev.github_url + '" target="_blank" rel="noopener">GitHub</a>');
      if (dev.linkedin_url) items.push('<a href="' + dev.linkedin_url + '" target="_blank" rel="noopener">LinkedIn</a>');
      if (dev.email) items.push('<a href="mailto:' + dev.email + '">Email</a>');
      el.innerHTML = items.join("");
    })
    .catch(function () {});
})();
