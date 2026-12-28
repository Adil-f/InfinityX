const form = document.getElementById("phish-form");
if (form) {
  form.addEventListener("submit", () => {
    const button = form.querySelector("button[type='submit']");
    if (button) button.textContent = "Scanning…";
  });
}
