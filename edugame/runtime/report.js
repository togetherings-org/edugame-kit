/* Edugame Kit: "Report a problem" on a game's website (docs/REPORTS.md). pages.py adds it to the website only, never to a zip.
 *
 * It puts a link in About and under "Download {game}". The panel shows what will be shared, then opens a new issue on GitHub with
 * it filled in. Nothing is sent until the person sends it there. window.EDUGAME_REPORT (added above this by pages.py) says where:
 * {repo, form, email, title, id, version, kit}. */
(function () {
  "use strict";
  var REPORT = window.EDUGAME_REPORT || {}, errors = [], box = null;

  // The last few errors, kept on this page only, in case they're reported.
  function keep(text, where) {
    text = String(text || "").replace(/\s+/g, " ").slice(0, 200) + (where ? " (" + where + ")" : "");
    if (errors.indexOf(text) < 0) errors = errors.concat(text).slice(-5);
  }
  window.addEventListener("error", function (e) {
    if (e.message) keep(e.message, e.filename ? e.filename.split(/[?#]/)[0].split("/").pop() + ":" + e.lineno : "");
  });
  window.addEventListener("unhandledrejection", function (e) { keep((e.reason && e.reason.message) || e.reason); });

  // In the same form as the helper's, so tools/kit_translations.py can read them.
  var KIT_WORDS = {
    en: { "kit.report": "Report a problem", "kit.report_intro": "This opens a form on GitHub, where you say what happened. Anyone can read it, so leave out names and anything private.", "kit.report_where": "Where did it happen?", "kit.report_here": "Here, on this website", "kit.report_learning": "Moodle or another learning system", "kit.report_zip": "A downloaded copy, without the internet", "kit.report_else": "Somewhere else", "kit.report_shared": "This will be filled in for you:", "kit.report_open": "Open the form", "kit.report_account": "The form needs a GitHub account, which is free.", "kit.report_email": "Send an email instead", "kit.report_copy": "Copy this text", "kit.report_copied": "Copied", "kit.report_select": "Select the text to copy it." },
    fr: { "kit.report": "Signaler un problème", "kit.report_intro": "Cela ouvre un formulaire sur GitHub, où tu dis ce qui s'est passé. Tout le monde peut le lire : n'écris pas de noms ni rien de privé.", "kit.report_where": "Où est-ce arrivé ?", "kit.report_here": "Ici, sur ce site", "kit.report_learning": "Moodle ou une autre plateforme d'apprentissage", "kit.report_zip": "Une copie téléchargée, sans internet", "kit.report_else": "Ailleurs", "kit.report_shared": "Ceci sera rempli pour toi :", "kit.report_open": "Ouvrir le formulaire", "kit.report_account": "Il faut un compte GitHub, qui est gratuit.", "kit.report_email": "Envoyer plutôt un e-mail", "kit.report_copy": "Copier ce texte", "kit.report_copied": "Copié", "kit.report_select": "Sélectionne le texte pour le copier." },
    es: { "kit.report": "Informar de un problema", "kit.report_intro": "Esto abre un formulario en GitHub, donde cuentas qué pasó. Cualquiera puede leerlo, así que no pongas nombres ni nada privado.", "kit.report_where": "¿Dónde pasó?", "kit.report_here": "Aquí, en este sitio web", "kit.report_learning": "Moodle u otra plataforma de aprendizaje", "kit.report_zip": "Una copia descargada, sin internet", "kit.report_else": "En otro lugar", "kit.report_shared": "Esto ya estará escrito:", "kit.report_open": "Abrir el formulario", "kit.report_account": "El formulario necesita una cuenta de GitHub, que es gratis.", "kit.report_email": "Enviar un correo", "kit.report_copy": "Copiar este texto", "kit.report_copied": "Copiado", "kit.report_select": "Selecciona el texto para copiarlo." },
    pt: { "kit.report": "Comunicar um problema", "kit.report_intro": "Isto abre um formulário no GitHub, onde dizes o que aconteceu. Qualquer pessoa o pode ler, por isso não escrevas nomes nem nada privado.", "kit.report_where": "Onde aconteceu?", "kit.report_here": "Aqui, neste site", "kit.report_learning": "No Moodle ou noutra plataforma de aprendizagem", "kit.report_zip": "Numa cópia transferida, sem Internet", "kit.report_else": "Noutro lugar", "kit.report_shared": "Isto já vai preenchido:", "kit.report_open": "Abrir o formulário", "kit.report_account": "O formulário precisa de uma conta do GitHub, que é gratuita.", "kit.report_email": "Enviar antes um e-mail", "kit.report_copy": "Copiar este texto", "kit.report_copied": "Copiado", "kit.report_select": "Seleciona o texto para o copiares." },
    "pt-BR": { "kit.report": "Relatar um problema", "kit.report_intro": "Isto abre um formulário no GitHub, onde você diz o que aconteceu. Qualquer pessoa pode ler, por isso não escreva nomes nem nada privado.", "kit.report_learning": "No Moodle ou em outra plataforma de aprendizagem", "kit.report_zip": "Em uma cópia baixada, sem internet", "kit.report_else": "Em outro lugar", "kit.report_email": "Enviar um e-mail", "kit.report_select": "Selecione o texto para copiá-lo." }
  };
  function t(key) {
    var E = window.EduGame, own = E && E.t ? E.t(key) : key, lang = (E && E.language && E.language()) || "en";
    if (own !== key) return own;                         // a game's own word, for a language the kit doesn't have
    var tries = [lang, lang.split("-")[0], "en"];
    for (var i = 0; i < tries.length; i++) if (KIT_WORDS[tries[i]] && KIT_WORDS[tries[i]][key]) return KIT_WORDS[tries[i]][key];
    return key;
  }
  function make(tag, props, kids) {
    var el = document.createElement(tag);
    Object.keys(props || {}).forEach(function (k) {
      if (k === "text") el.textContent = props[k]; else el.setAttribute(k, props[k]);
    });
    (kids || []).forEach(function (kid) { el.appendChild(kid); });
    return el;
  }

  // ------------------------------------------------------------ what's shared
  // In English whatever the game's language: it's for the people who fix the game.
  var PLACES = [["here", "On its website"], ["kolibri", "In Kolibri"], ["learning", "In Moodle or another learning system"],
                ["rachel", "On RACHEL"], ["zip", "A downloaded copy, without the internet"], ["else", "Somewhere else"]];
  function game() {
    var pkg = (window.EDUGAME_CONFIG || {}).package;
    return (REPORT.title || "") + (pkg ? ", " + pkg.id : "");
  }
  function about(saving) {
    var root = document.documentElement;
    return [["Game", game() + " " + (REPORT.version || "")], ["Edugame Kit", REPORT.kit],
            ["Page", location.origin + location.pathname + location.hash], ["Language", root.lang],
            ["Theme", root.getAttribute("data-theme")], ["Text size", root.getAttribute("data-text-size")],
            ["Window", window.innerWidth + " \u00d7 " + window.innerHeight], ["Browser", navigator.userAgent],
            ["Saved progress", saving], ["Errors", errors.length ? "\n- " + errors.join("\n- ") : "none"]];
  }
  function write(pairs) {
    return pairs.filter(function (p) { return p[1]; }).map(function (p) { return p[0] + ": " + p[1]; }).join("\n");
  }
  function details(where, saving) {
    if (where === "here") return write(about(saving));
    // Somewhere else: this browser's details would be the wrong ones, so the person adds what they know.
    return "Game: " + game() + "\nWhere: " + PLACES.filter(function (p) { return p[0] === where; })[0][1] +
      "\nVersion (About in the game says it): \nDevice and browser: ";
  }
  /** A new issue on GitHub with the details in it: in the repository's own form (its fields: game, device, language, more), or a blank one. */
  function address(text, fields) {
    var q = REPORT.form ? { template: REPORT.form, game: fields.game, device: fields.device, language: fields.language, more: text }
      : { body: "**What happened?**\n\n\n**How can we see it happen?**\n\n\n---\n" + text };
    return "https://github.com/" + REPORT.repo + "/issues/new?" + Object.keys(q).filter(function (k) { return q[k]; }).map(function (k) {
      return k + "=" + encodeURIComponent(q[k]);
    }).join("&");
  }

  // ------------------------------------------------------------------ the panel
  function open() {
    var E = window.EduGame, config = window.EDUGAME_CONFIG || {}, shut = document.querySelector(".eg-about .eg-about-close");
    if (shut) shut.click();
    if (box && box.parentNode) box.parentNode.removeChild(box);
    var saving = "", names = { here: t("kit.report_here"), kolibri: "Kolibri", learning: t("kit.report_learning"), rachel: "RACHEL",
                               zip: t("kit.report_zip"), "else": t("kit.report_else") };
    var close = make("button", { type: "button", "class": "eg-about-close", "aria-label": t("kit.keys_close"), text: "\u00d7" });
    var where = make("select", { id: "eg-report-where" }, PLACES.map(function (p) { return make("option", { value: p[0], text: names[p[0]] }); }));
    var text = make("pre", { "class": "eg-report-text", tabindex: "0", dir: "ltr", lang: "en", "aria-labelledby": "eg-report-shared" });
    var go = make("a", { "class": "eg-button eg-report-go", target: "_blank", rel: "noopener", text: t("kit.report_open") });
    var mail = make("a", { text: t("kit.report_email") }), copy = make("button", { type: "button", "class": "eg-report-link", text: t("kit.report_copy") });
    var said = make("span", { role: "status" });
    var others = [copy, document.createTextNode(" "), said];
    if (REPORT.email) others = [mail, document.createTextNode(" \u00b7 ")].concat(others);
    var card = make("div", { "class": "eg-card", "aria-labelledby": "eg-report-title" }, [close,
      make("h2", { id: "eg-report-title", text: t("kit.report") }), make("p", { text: t("kit.report_intro") }),
      make("p", {}, [make("label", { "for": "eg-report-where", text: t("kit.report_where") }), document.createTextNode(" "), where]),
      make("p", { id: "eg-report-shared", text: t("kit.report_shared") }), text,
      make("p", {}, [go]), make("p", { "class": "eg-facts", text: t("kit.report_account") }), make("p", {}, others)]);
    function show() {
      var at = where.value, here = at === "here";
      text.textContent = details(at, saving);
      said.textContent = "";
      go.href = address(text.textContent, { game: game(), device: here ? navigator.userAgent : "", language: here ? document.documentElement.lang : "" });
      mail.href = "mailto:" + REPORT.email + "?subject=" + encodeURIComponent(REPORT.title + ": a problem") +
        "&body=" + encodeURIComponent("What happened?\n\n\n\n" + text.textContent);
    }
    where.addEventListener("change", show);
    copy.addEventListener("click", function () {
      function no() {
        var range = document.createRange();
        range.selectNodeContents(text);
        window.getSelection().removeAllRanges();
        window.getSelection().addRange(range);
        said.textContent = t("kit.report_select");
      }
      if (!navigator.clipboard) return no();
      navigator.clipboard.writeText(text.textContent).then(function () { said.textContent = t("kit.report_copied"); }, no);
    });
    show();
    // A game's own page knows if its save could be read. (A menu or a front page has no save.)
    if (E.ready && !config.front && !(config.site && !config.site["package"])) E.ready().then(function (info) {
      saving = info && info.saveProblem ? info.saveProblem : "read without a problem";
      show();
    }).catch(function () { /* said in the errors */ });
    box = make("div", { "class": "eg-overlay eg-about eg-report", hidden: "" }, [card]);
    document.body.appendChild(box);
    E.dialog(box, { card: card, close: close, onClose: function () { if (box.parentNode) box.parentNode.removeChild(box); } }).open();
  }

  // ------------------------------------------------------------------ the links
  function add(place, before) {
    if (!place || place.querySelector(".eg-report-line")) return;
    var b = make("button", { type: "button", "class": "eg-report-link", text: t("kit.report") });
    b.addEventListener("click", open);
    place.insertBefore(make("p", { "class": "eg-report-line" }, [b]), before || null);
  }
  function fill() {
    if (!window.EduGame || !window.EduGame.dialog) return;
    var card = document.querySelector(".eg-about:not(.eg-report) .eg-card");
    if (card) add(card, card.querySelector(".eg-credits"));
    Array.prototype.forEach.call(document.querySelectorAll("[data-eg=get]"), function (g) { if (g.firstChild) add(g); });
  }
  window.EduGameReport = { address: address, write: write, where: REPORT };
  if (!REPORT.repo || REPORT.screens) return;
  document.addEventListener("DOMContentLoaded", function () {
    document.head.appendChild(make("style", { text:
      "button.eg-report-link.eg-report-link.eg-report-link{font:inherit;color:inherit;background:none!important;border:0!important;border-radius:0!important;box-shadow:none!important;padding:.3rem 0!important;min-height:0;text-decoration:underline;cursor:pointer}" +
      "button.eg-report-link.eg-report-link.eg-report-link:focus-visible{outline:3px solid currentColor;outline-offset:3px}" +
      ".eg-report select{font:inherit;max-width:100%;padding:.35rem;color:inherit;background:transparent;border:1px solid currentColor;border-radius:8px}" +
      ".eg-report select option{color:#1d232b;background:#fff}" +
      ".eg-report-text{font:.9rem/1.45 ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere;max-height:11rem;overflow:auto;margin:.3rem 0;padding:.6rem;border:1px solid currentColor;border-radius:8px}" +
      ".eg-report .eg-report-go{display:inline-block;padding:.6rem 1.2rem;border-radius:10px;background:var(--eg-accent);color:var(--eg-on-accent,#fff);font-weight:700;text-decoration:none}" }));
    fill();
    if (window.MutationObserver) new MutationObserver(fill).observe(document.body, { childList: true, subtree: true });
  });
})();
