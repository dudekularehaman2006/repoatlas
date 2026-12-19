/* Injects a 1-click "RepoAtlas Blueprint" action button onto public GitHub repo pages. */
(function () {
  var DEFAULT_STUDIO_URL = "http://127.0.0.1:8000";
  var BTN_ID = "repoatlas-inject-btn";
  var RESERVED_ROOTS = new Set([
    "settings", "explore", "marketplace", "notifications", "pulls",
    "issues", "topics", "trending", "collections", "sponsors", "login",
    "signup", "orgs", "features", "enterprise", "pricing", "search"
  ]);

  function getRepoUrlFromLocation() {
    var parts = window.location.pathname.split("/").filter(Boolean);
    if (parts.length < 2) return null;
    if (RESERVED_ROOTS.has(parts[0].toLowerCase())) return null;
    return "https://github.com/" + parts[0] + "/" + parts[1];
  }

  function openInRepoAtlas(repoUrl) {
    chrome.storage.sync.get({ studioUrl: DEFAULT_STUDIO_URL }, function (cfg) {
      var base = (cfg.studioUrl || DEFAULT_STUDIO_URL).replace(/\/+$/, "");
      var target = base + "/studio?repo=" + encodeURIComponent(repoUrl);
      window.open(target, "_blank", "noopener");
    });
  }

  function injectButton() {
    var repoUrl = getRepoUrlFromLocation();
    var existing = document.getElementById(BTN_ID);

    if (!repoUrl) {
      if (existing) existing.remove();
      return;
    }

    if (existing) {
      existing.dataset.repoUrl = repoUrl;
      return;
    }

    var actionsBar =
      document.querySelector("ul.pagehead-actions") ||
      document.querySelector("#repository-details-container ul");
    if (!actionsBar) return;

    var li = document.createElement("li");
    li.id = BTN_ID;
    li.dataset.repoUrl = repoUrl;

    var btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = "RepoAtlas Blueprint";
    btn.title = "Open this repository in RepoAtlas Studio";
    btn.style.cssText =
      "display:inline-flex;align-items:center;gap:6px;padding:4px 12px;" +
      "border-radius:6px;border:1px solid #00d9ff;background:#01040a;color:#00d9ff;" +
      "font-size:12px;font-weight:600;cursor:pointer;line-height:20px;";

    btn.addEventListener("mouseenter", function () {
      btn.style.background = "#00d9ff";
      btn.style.color = "#01040a";
    });
    btn.addEventListener("mouseleave", function () {
      btn.style.background = "#01040a";
      btn.style.color = "#00d9ff";
    });
    btn.addEventListener("click", function () {
      openInRepoAtlas(li.dataset.repoUrl);
    });

    li.appendChild(btn);
    actionsBar.prepend(li);
  }

  injectButton();
  document.addEventListener("turbo:load", injectButton);
  document.addEventListener("pjax:end", injectButton);
})();
