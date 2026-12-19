/* Shared Header, Footer, and Developer Profile Hydration across all Swiss pages */
(function () {
  var path = window.location.pathname;
  var page = path === "/" ? "home" : path.replace(/^\//, "").split("/")[0];

  var headerHtml =
    '<header class="swiss-header">' +
    '  <div class="swiss-header-inner">' +
    '    <a href="/" class="wordmark">REPOATLAS</a>' +
    '    <nav class="swiss-nav" aria-label="Primary">' +
    '      <a href="/" class="' + (page === "home" ? "active" : "") + '">Home</a>' +
    '      <a href="/studio" class="' + (page === "studio" ? "active" : "") + '">Studio</a>' +
    '      <a href="/architecture" class="' + (page === "architecture" ? "active" : "") + '">Architecture</a>' +
    '      <a href="/about" class="' + (page === "about" ? "active" : "") + '">About</a>' +
    '    </nav>' +
    '    <a href="/studio" class="pill-cta">Open Studio</a>' +
    '  </div>' +
    '</header>';

  var footerHtml =
    '<footer class="swiss-footer">' +
    '  <div class="container">' +
    '    <div class="footer-grid">' +
    '      <div>' +
    '        <h4>RepoAtlas</h4>' +
    '        <p style="margin:0; font-size:14px;">Automated Repository Documentation, AST Dependency Graph, Ethical Open-Source Learning &amp; Architecture Breakdown Platform.</p>' +
    '      </div>' +
    '      <div>' +
    '        <h4>Navigation</h4>' +
    '        <ul>' +
    '          <li><a href="/">Home</a></li>' +
    '          <li><a href="/studio">Studio Analyzer</a></li>' +
    '          <li><a href="/architecture">System Architecture</a></li>' +
    '          <li><a href="/about">About Rehaman</a></li>' +
    '        </ul>' +
    '      </div>' +
    '      <div>' +
    '        <h4>Deliverables</h4>' +
    '        <ul>' +
    '          <li><a href="/studio">Clickable PDF Dossier</a></li>' +
    '          <li><a href="/studio">Sectioned HTML Explorer</a></li>' +
    '          <li><a href="/studio">Markdown Blueprint</a></li>' +
    '          <li><a href="/architecture">SPDX License Audit</a></li>' +
    '        </ul>' +
    '      </div>' +
    '      <div>' +
    '        <h4>Contact &amp; Socials</h4>' +
    '        <div id="footerContactList"></div>' +
    '      </div>' +
    '    </div>' +
    '  </div>' +
    '</footer>';

  var headerMount = document.getElementById("headerMount");
  var footerMount = document.getElementById("footerMount");
  if (headerMount) headerMount.innerHTML = headerHtml;
  if (footerMount) footerMount.innerHTML = footerHtml;

  fetch("/api/developer")
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (dev) {
      if (!dev) return;
      var saved = localStorage.getItem("repoatlas_dev_profile");
      if (saved) {
        try { dev = Object.assign({}, dev, JSON.parse(saved)); } catch (e) {}
      }
      var list = document.getElementById("footerContactList");
      if (!list) return;
      var rows = [];
      var ghIcon = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61c3.14-.35 6.44-1.54 6.44-7A5.44 5.44 0 0 0 20 4.77 5.07 5.07 0 0 0 19.91 1S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0C6.27.65 5.09 1 5.09 1A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 3.78c0 5.42 3.3 6.61 6.44 7A3.37 3.37 0 0 0 9 18.13V22"/></svg>';
      var inIcon = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-2-2 2 2 0 0 0-2 2v7h-4v-7a6 6 0 0 1 6-6z"/><rect x="2" y="9" width="4" height="12"/><circle cx="4" cy="4" r="2"/></svg>';
      var mailIcon = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg>';
      if (dev.github_url) rows.push('<div class="footer-contact-row">' + ghIcon + '<a href="' + dev.github_url + '" target="_blank" rel="noopener">GitHub</a></div>');
      if (dev.linkedin_url) rows.push('<div class="footer-contact-row">' + inIcon + '<a href="' + dev.linkedin_url + '" target="_blank" rel="noopener">LinkedIn</a></div>');
      if (dev.email) rows.push('<div class="footer-contact-row">' + mailIcon + '<a href="mailto:' + dev.email + '">' + dev.email + '</a></div>');
      list.innerHTML = rows.join("");
    })
    .catch(function () {});
})();
