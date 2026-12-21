/**
 * Shared REST API Client for GradePortal.
 * Every interactive operation in the UI uses fetch() against /api/v1/... endpoints.
 */

function getCookie(name) {
  const cookies = document.cookie ? document.cookie.split(";") : [];
  for (let i = 0; i < cookies.length; i += 1) {
    const cookie = cookies[i].trim();
    if (cookie.startsWith(`${name}=`)) {
      return decodeURIComponent(cookie.substring(name.length + 1));
    }
  }
  return "";
}

function showToast(message, type = "success") {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    document.body.appendChild(container);
  }
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => {
    el.remove();
  }, 3600);
}

function extractApiError(payload) {
  if (!payload) return "Có lỗi xảy ra khi gọi API.";
  if (typeof payload === "string") return payload;
  if (payload.detail) return payload.detail;
  if (payload.non_field_errors && payload.non_field_errors.length) {
    return payload.non_field_errors[0];
  }
  const keys = Object.keys(payload);
  if (keys.length > 0) {
    const val = payload[keys[0]];
    if (Array.isArray(val) && val.length) return `${keys[0]}: ${val[0]}`;
    if (typeof val === "string") return val;
  }
  return "Yêu cầu không hợp lệ.";
}

async function apiFetch(url, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const headers = {
    Accept: "application/json",
    ...(options.headers || {}),
  };

  if (options.body && !(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  if (!["GET", "HEAD", "OPTIONS", "TRACE"].includes(method)) {
    headers["X-CSRFToken"] = getCookie("csrftoken");
  }

  const response = await fetch(url, {
    credentials: "same-origin",
    ...options,
    method,
    headers,
  });

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : null;

  if (!response.ok) {
    const errMsg = extractApiError(data);
    throw new Error(errMsg);
  }
  return data;
}

function openModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.add("open");
}

function closeModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.remove("open");
}

function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function setupPasswordVisibilityToggles(root = document) {
  const passwordInputs = [];
  if (root instanceof HTMLInputElement && root.type === "password") {
    passwordInputs.push(root);
  }
  root.querySelectorAll('input[type="password"]:not([data-password-toggle])').forEach((input) => {
    passwordInputs.push(input);
  });

  passwordInputs.forEach((input) => {
    if (input.dataset.passwordToggle) return;
    input.dataset.passwordToggle = "true";

    const wrapper = document.createElement("div");
    wrapper.className = "password-field";
    input.parentNode.insertBefore(wrapper, input);
    wrapper.appendChild(input);

    const button = document.createElement("button");
    button.type = "button";
    button.className = "password-toggle";
    button.setAttribute("aria-label", "Hiện mật khẩu");
    button.setAttribute("title", "Hiện mật khẩu");
    button.innerHTML = '<span class="password-eye-open" aria-hidden="true">Hiện</span><span class="password-eye-off" aria-hidden="true">Ẩn</span>';

    button.addEventListener("click", () => {
      const willShow = input.type === "password";
      input.type = willShow ? "text" : "password";
      button.classList.toggle("is-visible", willShow);
      button.setAttribute("aria-label", willShow ? "Ẩn mật khẩu" : "Hiện mật khẩu");
      button.setAttribute("title", willShow ? "Ẩn mật khẩu" : "Hiện mật khẩu");
      input.focus();
    });

    wrapper.appendChild(button);
  });
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", () => setupPasswordVisibilityToggles());
} else {
  setupPasswordVisibilityToggles();
}

const passwordToggleObserver = new MutationObserver((mutations) => {
  for (const mutation of mutations) {
    if (mutation.type === "childList") {
      setupPasswordVisibilityToggles(
        mutation.addedNodes.length === 1 && mutation.addedNodes[0].nodeType === Node.ELEMENT_NODE
          ? mutation.addedNodes[0]
          : document
      );
    }

    if (
      mutation.type === "attributes"
      && mutation.attributeName === "type"
      && mutation.target instanceof HTMLInputElement
      && mutation.target.type === "password"
      && !mutation.target.dataset.passwordToggle
    ) {
      setupPasswordVisibilityToggles();
    }
  }
});

passwordToggleObserver.observe(document.documentElement, {
  childList: true,
  subtree: true,
  attributes: true,
  attributeFilter: ["type"],
});
