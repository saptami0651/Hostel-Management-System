document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("loginForm");
  if (!form) return;

  form.addEventListener("submit", (e) => {
    const uid = document.getElementById("user_id").value.trim();
    const pwd = document.getElementById("password").value.trim();
    if (!uid || !pwd) {
      e.preventDefault();
      alert("Please enter both username and password.");
    }
  });
});
