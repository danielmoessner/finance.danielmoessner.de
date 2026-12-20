export function setupTradePdf({ ready, setButtonBusy }) {
  ready(function () {
    document.addEventListener("change", async function (event) {
      const input = event.target.closest("[data-read-trade-pdf]");
      if (!input) return;

      const form = input.closest("form");
      const file = input.files[0];

      if (!file) return;

      const data = new FormData();
      data.append("pdf", file);
      data.append(
        "csrfmiddlewaretoken",
        form.elements.csrfmiddlewaretoken.value,
      );

      const fields = form.querySelectorAll(
        "input:not([type='hidden']), select, textarea",
      );
      const submit = form.querySelector("button[type='submit']");
      fields.forEach((field) => {
        field.disabled = true;
      });
      setButtonBusy(submit, true, "Reading...");

      try {
        const response = await fetch(input.dataset.action, {
          method: "POST",
          body: data,
        });
        const result = await response.json();
        if (!response.ok) {
          throw new Error(result.error || "Could not read PDF");
        }

        for (const [name, value] of Object.entries(result)) {
          const field = form.elements[name];
          if (field && value !== null) field.value = value;
        }
      } catch (error) {
        console.error(error);
      } finally {
        fields.forEach((field) => {
          field.disabled = false;
        });
        setButtonBusy(submit, false);
      }
    });
  });
}
