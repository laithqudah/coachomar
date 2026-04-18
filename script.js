const toggle = document.querySelector(".menu-toggle");
const nav = document.querySelector(".site-nav");
const form = document.querySelector("[data-contact-form]");
const note = document.querySelector(".form-note");
const programSelect = document.querySelector("[data-program-select]");
const bookingList = document.querySelector("[data-booking-list]");
const bookingCount = document.querySelector("[data-booking-count]");
const goalFilter = document.querySelector("[data-goal-filter]");
const refreshButton = document.querySelector("[data-refresh-bookings]");
const loginForm = document.querySelector("[data-login-form]");
const logoutButton = document.querySelector("[data-logout]");

if (toggle && nav) {
  toggle.addEventListener("click", () => {
    const isOpen = nav.classList.toggle("is-open");
    document.body.classList.toggle("nav-open", isOpen);
    toggle.setAttribute("aria-expanded", String(isOpen));
  });

  nav.addEventListener("click", (event) => {
    if (event.target.matches("a")) {
      nav.classList.remove("is-open");
      document.body.classList.remove("nav-open");
      toggle.setAttribute("aria-expanded", "false");
    }
  });
}

if (programSelect) {
  const program = new URLSearchParams(window.location.search).get("program");
  if (program) {
    const matchingOption = Array.from(programSelect.options).find((option) => option.value === program);
    if (matchingOption) {
      programSelect.value = program;
    }
  }
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || "Something went wrong.");
  }
  return data;
}

function formatDate(value) {
  return new Intl.DateTimeFormat("en", {
    dateStyle: "medium",
    timeStyle: "short"
  }).format(new Date(value));
}

function escapeHtml(value) {
  return String(value || "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    "\"": "&quot;",
    "'": "&#039;"
  })[character]);
}

if (form && note) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const submitButton = form.querySelector("button[type='submit']");
    const formData = new FormData(form);
    const request = {
      name: String(formData.get("name") || "").trim(),
      email: String(formData.get("email") || "").trim(),
      phone: String(formData.get("phone") || "").trim(),
      goal: String(formData.get("goal") || "").trim(),
      program: String(formData.get("program") || "Not sure yet").trim(),
      message: String(formData.get("message") || "").trim()
    };

    submitButton.disabled = true;
    submitButton.textContent = "Sending...";
    note.textContent = "";

    try {
      const saved = await requestJson("/api/bookings", {
        method: "POST",
        body: JSON.stringify(request)
      });

      note.innerHTML = `Request sent. Booking ID: <strong>${saved.booking.id}</strong>. Omar will reply soon.`;
      form.reset();
    } catch (error) {
      const savedRequests = JSON.parse(localStorage.getItem("coachingRequests") || "[]");
      const fallback = { ...request, id: `offline-${Date.now()}`, createdAt: new Date().toISOString() };
      savedRequests.push(fallback);
      localStorage.setItem("coachingRequests", JSON.stringify(savedRequests));
      note.textContent = "Saved in this browser. Start the local server to send it to Omar's dashboard.";
    } finally {
      submitButton.disabled = false;
      submitButton.textContent = "Request a session";
    }
  });
}

if (loginForm) {
  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const loginNote = loginForm.querySelector(".form-note");
    const submitButton = loginForm.querySelector("button[type='submit']");
    const formData = new FormData(loginForm);

    submitButton.disabled = true;
    submitButton.textContent = "Checking...";
    loginNote.textContent = "";

    try {
      await requestJson("/api/login", {
        method: "POST",
        body: JSON.stringify({ password: formData.get("password") })
      });
      window.location.href = "/admin.html";
    } catch (error) {
      loginNote.textContent = error.message;
    } finally {
      submitButton.disabled = false;
      submitButton.textContent = "Open dashboard";
    }
  });
}

if (logoutButton) {
  logoutButton.addEventListener("click", async () => {
    await requestJson("/api/logout", { method: "POST", body: "{}" }).catch(() => {});
    window.location.href = "/login.html";
  });
}

function renderBookings(bookings) {
  if (!bookingList || !bookingCount) return;

  const selectedGoal = goalFilter ? goalFilter.value : "";
  const visibleBookings = selectedGoal
    ? bookings.filter((booking) => booking.goal === selectedGoal)
    : bookings;

  bookingCount.textContent = String(visibleBookings.length);

  if (!visibleBookings.length) {
    bookingList.innerHTML = `<p class="empty-state">No requests match this view yet.</p>`;
    return;
  }

  bookingList.innerHTML = visibleBookings
    .map((booking) => {
      const program = escapeHtml(booking.program || "Not sure yet");
      const name = escapeHtml(booking.name);
      const message = escapeHtml(booking.message || "No message provided.");
      const email = escapeHtml(booking.email);
      const phone = escapeHtml(booking.phone || "Not provided");
      const goal = escapeHtml(booking.goal);
      const createdAt = escapeHtml(formatDate(booking.createdAt));

      return `
      <article class="booking-card">
        <div>
          <p class="eyebrow blue">${program}</p>
          <h3>${name}</h3>
          <p>${message}</p>
        </div>
        <dl>
          <div><dt>Email</dt><dd><a href="mailto:${email}">${email}</a></dd></div>
          <div><dt>Phone</dt><dd>${phone}</dd></div>
          <div><dt>Goal</dt><dd>${goal}</dd></div>
          <div><dt>Received</dt><dd>${createdAt}</dd></div>
        </dl>
      </article>
    `;
    })
    .join("");
}

async function loadBookings() {
  if (!bookingList) return;

  bookingList.innerHTML = `<p class="empty-state">Loading requests...</p>`;

  try {
    const data = await requestJson("/api/bookings");
    renderBookings(data.bookings || []);
  } catch (error) {
    if (error.message === "Admin login required.") {
      window.location.href = "/login.html";
      return;
    }
    bookingList.innerHTML = `<p class="empty-state">${escapeHtml(error.message)}</p>`;
  }
}

if (bookingList) {
  loadBookings();
}

if (goalFilter) {
  goalFilter.addEventListener("change", loadBookings);
}

if (refreshButton) {
  refreshButton.addEventListener("click", loadBookings);
}
