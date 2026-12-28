const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
if (reduce) {
  document.body.classList.add("reduce-motion");
} else {
  document.querySelectorAll(".panel, .hero, .stats article").forEach((node, index) => {
    node.style.animationDelay = `${Math.min(index * 0.05, 0.35)}s`;
  });
}
