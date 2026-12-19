(function () {
  var DEFAULT_URL = "http://127.0.0.1:8000";
  var input = document.getElementById("studioUrl");
  var msg = document.getElementById("msg");

  chrome.storage.sync.get({ studioUrl: DEFAULT_URL }, function (cfg) {
    input.value = cfg.studioUrl || DEFAULT_URL;
  });

  document.getElementById("saveBtn").addEventListener("click", function () {
    var val = (input.value.trim() || DEFAULT_URL).replace(/\/+$/, "");
    chrome.storage.sync.set({ studioUrl: val }, function () {
      msg.textContent = "Saved server URL.";
    });
  });

  document.getElementById("openCurrentBtn").addEventListener("click", function () {
    var base = (input.value.trim() || DEFAULT_URL).replace(/\/+$/, "");
    chrome.tabs.query({ active: true, currentWindow: true }, function (tabs) {
      var tab = tabs && tabs[0];
      if (!tab || !tab.url || tab.url.indexOf("https://github.com/") !== 0) {
        chrome.tabs.create({ url: base + "/studio" });
        return;
      }
      var parsed = new URL(tab.url);
      var parts = parsed.pathname.split("/").filter(Boolean);
      if (parts.length < 2) {
        chrome.tabs.create({ url: base + "/studio" });
        return;
      }
      var repoUrl = "https://github.com/" + parts[0] + "/" + parts[1];
      chrome.tabs.create({ url: base + "/studio?repo=" + encodeURIComponent(repoUrl) });
    });
  });
})();
