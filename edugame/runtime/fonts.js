/* The kit's reading fonts, for a game whose edugame.json chooses them ("fonts"; docs/FONTS.md). The build adds this to the end
 * of edugame.js. The styles go first in the head, so the game's own come after them and win. */
(function () {
  "use strict";
  var CSS = "__EDUGAME_FONTS__";
  // The files are beside this one: a front page loads it from play/.
  var here = document.currentScript && document.currentScript.src ? document.currentScript.src.replace(/[^\/]*$/, "") : "";
  var style = document.createElement("style"), head = document.head || document.documentElement;
  style.id = "edugame-fonts";
  style.textContent = CSS.split("{here}").join(here);
  head.insertBefore(style, head.firstChild);
})();
