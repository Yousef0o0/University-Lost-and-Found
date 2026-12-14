document.addEventListener("DOMContentLoaded", function () {
    // Dismiss flash alerts
    document.querySelectorAll(".alert-close").forEach(function (btn) {
        btn.addEventListener("click", function () {
            btn.parentElement.remove();
        });
    });

    // Confirm delete actions
    document.querySelectorAll("form.confirm-delete").forEach(function (form) {
        form.addEventListener("submit", function (e) {
            if (!confirm("Are you sure you want to delete this item? This action cannot be undone.")) {
                e.preventDefault();
            }
        });
    });
});
