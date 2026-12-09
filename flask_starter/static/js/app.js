/**
 * LFMIS Client-side Helpers
 * - Camera/gallery live image preview
 * - Demo payment total calculator
 * - Role selector toggle on registration
 */

function previewProduceImage(input) {
  const preview = document.getElementById("imagePreview");
  const fileNameLabel = document.getElementById("selectedImageName");
  if (!input.files || !input.files[0]) {
    return;
  }

  const file = input.files[0];
  if (fileNameLabel) {
    fileNameLabel.textContent = file.name;
  }

  // Clear the sibling file input so only the most recently chosen file is submitted
  const otherInputName = input.name === "camera_image" ? "gallery_image" : "camera_image";
  const otherInput = document.querySelector(`input[name="${otherInputName}"]`);
  if (otherInput) {
    otherInput.value = "";
  }

  const reader = new FileReader();
  reader.onload = function (e) {
    if (preview) {
      preview.src = e.target.result;
      preview.classList.remove("d-none");
    }
  };
  reader.readAsDataURL(file);
}

function updateOrderTotal(inputEl, unitPrice, totalTargetId) {
  const target = document.getElementById(totalTargetId);
  if (!target) return;
  const qty = parseFloat(inputEl.value) || 0;
  const maxQty = parseFloat(inputEl.max) || 0;
  const clamped = Math.max(0, Math.min(qty, maxQty));
  const total = (clamped * unitPrice).toFixed(2);
  target.textContent = "₹" + total;
}

document.addEventListener("DOMContentLoaded", function () {
  // Registration role selector cards
  const roleRadios = document.querySelectorAll('input[name="role"]');
  const upiWrapper = document.getElementById("upiFieldWrapper");

  function syncRoleUI() {
    const selected = document.querySelector('input[name="role"]:checked');
    if (!selected) return;
    document.querySelectorAll(".role-card").forEach(function (card) {
      card.classList.toggle("selected", card.dataset.role === selected.value);
    });
    if (upiWrapper) {
      upiWrapper.classList.toggle("d-none", selected.value !== "farmer");
    }
  }

  roleRadios.forEach(function (radio) {
    radio.addEventListener("change", syncRoleUI);
  });
  syncRoleUI();
});
