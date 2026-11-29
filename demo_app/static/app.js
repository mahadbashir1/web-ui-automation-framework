// QA Shop client-side behaviour: AJAX add-to-cart with toast feedback and
// toggling of the card-number field on the checkout page.
(function () {
  "use strict";

  const toast = document.querySelector("[data-testid='toast']");
  let toastTimer = null;

  function showToast(message) {
    if (!toast) return;
    toast.textContent = message;
    toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toast.hidden = true; }, 4000);
  }

  document.querySelectorAll(".add-to-cart").forEach(function (button) {
    button.addEventListener("click", async function () {
      button.disabled = true;
      button.textContent = "Adding...";
      try {
        const response = await fetch("/api/cart", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ product_id: Number(button.dataset.productId), quantity: 1 }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Request failed");
        const badge = document.querySelector("[data-testid='cart-count']");
        if (badge) badge.textContent = data.cart_count;
        showToast(data.product + " added to cart");
        button.textContent = "Added";
      } catch (err) {
        showToast("Could not add item: " + err.message);
        button.textContent = "Add to cart";
      } finally {
        setTimeout(function () {
          button.disabled = false;
          button.textContent = "Add to cart";
        }, 800);
      }
    });
  });

  const cardFields = document.querySelector("[data-testid='card-fields']");
  document.querySelectorAll("input[name='payment_method']").forEach(function (radio) {
    radio.addEventListener("change", function () {
      if (cardFields) cardFields.hidden = radio.value !== "card";
    });
  });
})();
