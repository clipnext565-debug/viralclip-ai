document.addEventListener("DOMContentLoaded", () => {
    console.log("ViralClip AI Ready!");

    const form = document.querySelector("#uploadForm");

    if (form) {
        form.addEventListener("submit", function () {
            const button = form.querySelector("button[type='submit']");

            if (button) {
                button.disabled = true;
                button.innerText = "Processing...";
            }
        });
    }
});
