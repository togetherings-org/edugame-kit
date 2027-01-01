/* Number Hunt's screens, for its screens page (docs/SCREENS.md). The first random number picks the secret: 0.41 is 42. */
(function () {
  "use strict";
  function guess(n) { return [{ fill: ["#guess", n] }, "#btn-guess", { wait: "#history li:last-child" }, { pause: 50 }]; }
  function play(numbers) {
    return numbers.reduce(function (steps, n) { return steps.concat(guess(n)); }, ["#btn-start"]);
  }
  var best = { main: { score: 7, seconds: 48, plays: 1 } };

  EduGameScreens.add("best", { name: "Played before", results: best });
  EduGameScreens.add("first", { name: "First guess", steps: play([]), random: [0.41] });
  EduGameScreens.add("playing", { name: "Playing", steps: play([50, 25]), random: [0.41] });
  EduGameScreens.add("range", { name: "Not a number to guess", steps: play([50]).concat([{ fill: ["#guess", 500] },
    function () { document.getElementById("guess-form").noValidate = true; }, "#btn-guess", { wait: "#play-error" }]), random: [0.41] });
  EduGameScreens.add("found", { name: "Found it", steps: play([50, 25, 42]).concat([{ wait: "#done" }]), random: [0.41] });
})();
