document.addEventListener("DOMContentLoaded", () => {
  const sidebar = document.getElementById("appSidebar");
  const toggleBtn = document.getElementById("sidebarToggle");

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", () => {
      sidebar.classList.toggle("show");
    });
  }

  // Confirmation prompt for destructive or status-changing forms
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      const message = form.getAttribute("data-confirm") || "Are you sure?";
      if (!window.confirm(message)) {
        event.preventDefault();
      }
    });
  });

  // Mark individual notification as read via Fetch API
  document.querySelectorAll("[data-mark-read-url]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const url = btn.getAttribute("data-mark-read-url");
      const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute("content");
      if (!url) return;

      try {
        const res = await fetch(url, {
          method: "POST",
          headers: {
            "X-CSRFToken": csrfToken || "",
            "X-Requested-With": "XMLHttpRequest",
          },
        });
        if (res.ok) {
          window.location.reload();
        }
      } catch (err) {
        console.error("Failed to mark notification read:", err);
      }
    });
  });
});
