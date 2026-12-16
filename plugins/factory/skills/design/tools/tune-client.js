// Put this file beside each direction page and load it last: <script src="tune-client.js"></script>.
// It lets tune.html read and set the page's CSS custom properties across file:// frames. A page that draws by
// script (a canvas, a shader, a texture) reads the same properties and listens for "tune:change".
(function () {
  var root = document.documentElement;
  var loadedFonts = {};

  function loadFont(family) {
    if (!family || loadedFonts[family]) return;
    loadedFonts[family] = true;
    var link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = "https://fonts.googleapis.com/css2?family=" + encodeURIComponent(family).replace(/%20/g, "+") +
      ":wght@300;400;500;600;700&display=swap";
    document.head.appendChild(link);
  }

  function read(names) {
    var style = getComputedStyle(root);
    var values = {};
    names.forEach(function (name) { values[name] = style.getPropertyValue(name).trim(); });
    return values;
  }

  window.addEventListener("message", function (event) {
    var data = event.data || {};
    if (data.type === "tune:read") {
      event.source.postMessage({ type: "tune:values", frame: data.frame, values: read(data.names || []) }, "*");
    } else if (data.type === "tune:set") {
      Object.keys(data.values || {}).forEach(function (name) {
        var value = data.values[name];
        if (data.fonts && data.fonts.indexOf(name) >= 0) {
          loadFont(String(value).split(",")[0].replace(/["']/g, "").trim());
        }
        if (value === null || value === "") root.style.removeProperty(name);
        else root.style.setProperty(name, value);
      });
      window.dispatchEvent(new CustomEvent("tune:change", { detail: read(Object.keys(data.values || {})) }));
    }
  });
  if (window.parent !== window) window.parent.postMessage({ type: "tune:hello", href: location.pathname }, "*");
})();
