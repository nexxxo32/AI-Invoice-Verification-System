
document.addEventListener("DOMContentLoaded", function () {
    console.log("InvoiceAI application loaded successfully.");

    // Show the selected invoice filename
    const fileInput = document.querySelector('input[name="invoice"]');

    if (fileInput) {
        fileInput.addEventListener("change", function () {
            if (this.files.length > 0) {
                console.log("Selected invoice:", this.files[0].name);
            }
        });
    }

    // Prevent accidental multiple submissions
    const uploadForm = document.querySelector('form[action="/upload"]');

    if (uploadForm) {
        uploadForm.addEventListener("submit", function () {
            const uploadButton = uploadForm.querySelector('button[type="submit"]');

            if (uploadButton) {
                uploadButton.disabled = true;
                uploadButton.textContent = "Processing...";
            }
        });
    }
});
