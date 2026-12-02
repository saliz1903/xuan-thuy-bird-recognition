(function () {
  "use strict";

  function $(id) {
    return document.getElementById(id);
  }

  function scrollToContactWithOffset() {
    const target = $("contact");
    if (!target) return;

    const header = document.querySelector("header");
    const headerHeight = header ? header.getBoundingClientRect().height : 0;
    const top = target.getBoundingClientRect().top + window.pageYOffset - (headerHeight + 16);

    window.scrollTo({ top, behavior: "smooth" });
  }

  async function submitContactForm(e) {
    e.preventDefault();

    const nameEl = $("contactName");
    const emailEl = $("contactEmail");
    const messageEl = $("contactMessage");
    const statusEl = $("contactStatus");
    const submitBtn = $("contactSubmit");

    if (!nameEl || !emailEl || !messageEl || !statusEl || !submitBtn) return;

    const payload = {
      name: String(nameEl.value || "").trim(),
      email: String(emailEl.value || "").trim(),
      message: String(messageEl.value || "").trim(),
    };

    statusEl.textContent = "";
    submitBtn.disabled = true;

    try {
      const res = await fetch("/api/feedback/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "same-origin",
        body: JSON.stringify(payload),
      });

      const data = await res.json().catch(() => null);

      if (!res.ok) {
        statusEl.textContent = (data && data.message) || "Gửi phản hồi thất bại. Vui lòng thử lại.";
        return;
      }

      statusEl.textContent = (data && data.message) || "Gửi phản hồi thành công!";
      nameEl.value = "";
      emailEl.value = "";
      messageEl.value = "";
    } catch (err) {
      console.error(err);
      statusEl.textContent = "Gửi phản hồi thất bại. Vui lòng thử lại.";
    } finally {
      submitBtn.disabled = false;
    }
  }

  window.addEventListener("DOMContentLoaded", function () {
    // Smooth scroll when arriving with /#contact
    if (window.location.hash === "#contact") {
      // allow layout to settle
      setTimeout(scrollToContactWithOffset, 50);
    }

    // Smooth scroll on homepage nav click
    document.querySelectorAll('a[href="#contact"]').forEach((a) => {
      a.addEventListener("click", function (e) {
        const target = $("contact");
        if (!target) return;
        e.preventDefault();
        scrollToContactWithOffset();
        history.replaceState(null, "", "#contact");
      });
    });

    const form = $("contactForm");
    if (form) {
      form.addEventListener("submit", submitContactForm);
    }
  });
})();
