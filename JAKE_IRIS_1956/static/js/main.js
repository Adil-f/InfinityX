document.querySelectorAll(".copy-btn").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const area = btn.closest("section")?.querySelector("textarea[name='body']");
    if (!area) return;
    try {
      await navigator.clipboard.writeText(area.value);
      btn.textContent = "Copied";
    } catch (_err) {
      area.select();
    }
  });
});
