const API_URL =
    window.location.port === "8000"
        ? "/api"
        : "http://127.0.0.1:8000/api";

function extractErrorMessage(payload, fallback) {
    if (!payload) return fallback;
    if (typeof payload.detail === "string") return payload.detail;
    if (Array.isArray(payload.detail)) {
        return payload.detail
            .map((err) => {
                const field = Array.isArray(err.loc)
                    ? err.loc.slice(1).join(".")
                    : "";
                return field ? `${field}: ${err.msg}` : err.msg;
            })
            .join(" | ");
    }
    return fallback;
}

async function apiRequest(endpoint, options = {}) {
    const config = {
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {}),
        },
        ...options,
    };

    let response;
    try {
        response = await fetch(`${API_URL}${endpoint}`, config);
    } catch (_networkError) {
        throw new Error(
            "Unable to connect to Noor Foods API. Ensure FastAPI is running on port 8000."
        );
    }

    if (response.status === 204) {
        return null;
    }

    let payload = null;
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
        payload = await response.json().catch(() => null);
    }

    if (!response.ok) {
        const fallback = `Request failed (${response.status} ${response.statusText})`;
        throw new Error(extractErrorMessage(payload, fallback));
    }

    return payload;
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

function formatCurrency(value) {
    const num = Number(value || 0);
    return `Rs. ${num.toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    })}`;
}

function formatDate(isoString) {
    if (!isoString) return "—";
    const date = new Date(isoString);
    if (Number.isNaN(date.getTime())) return "—";
    return date.toLocaleDateString("en-US", {
        year: "numeric",
        month: "short",
        day: "numeric",
    });
}

function formatDateTime(isoString) {
    if (!isoString) return "—";
    const date = new Date(isoString);
    if (Number.isNaN(date.getTime())) return "—";
    return date.toLocaleString("en-US", {
        year: "numeric",
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
    });
}

function debounce(fn, delay = 280) {
    let timer;
    return (...args) => {
        clearTimeout(timer);
        timer = setTimeout(() => fn(...args), delay);
    };
}

function stockBadge(quantity, threshold = 10) {
    const qty = Number(quantity ?? 0);
    if (qty <= 0) {
        return `<span class="badge badge-danger">Out of Stock (0)</span>`;
    }
    if (qty <= threshold) {
        return `<span class="badge badge-warning">Low Stock (${qty})</span>`;
    }
    return `<span class="badge badge-success">In Stock (${qty})</span>`;
}

function statusBadge(status) {
    const map = {
        Pending: "badge-warning",
        Processing: "badge-info",
        Shipped: "badge-purple",
        Delivered: "badge-success",
        Cancelled: "badge-danger",
    };
    const cls = map[status] || "badge-neutral";
    return `<span class="badge ${cls}">${escapeHtml(status)}</span>`;
}

function ensureToastContainer() {
    let container = document.getElementById("toastContainer");
    if (!container) {
        container = document.createElement("div");
        container.id = "toastContainer";
        container.className = "toast-container";
        container.setAttribute("aria-live", "polite");
        document.body.appendChild(container);
    }
    return container;
}

function showToast(message, type = "info", duration = 4200) {
    const container = ensureToastContainer();
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <span>${escapeHtml(message)}</span>
        <button type="button" class="toast-close" aria-label="Dismiss notification">&times;</button>
    `;

    const dismiss = () => {
        if (toast.parentNode) toast.remove();
    };
    toast.querySelector(".toast-close").addEventListener("click", dismiss);
    container.appendChild(toast);

    if (duration > 0) {
        setTimeout(dismiss, duration);
    }
}

function confirmDialog({
    title = "Confirm Action",
    message = "Are you sure you want to proceed?",
    confirmText = "Confirm",
    danger = true,
} = {}) {
    return new Promise((resolve) => {
        const backdrop = document.createElement("div");
        backdrop.className = "modal-backdrop open";
        backdrop.innerHTML = `
            <div class="modal modal-sm" role="dialog" aria-modal="true" aria-labelledby="confirmTitle">
                <div class="modal-header">
                    <h3 class="modal-title" id="confirmTitle">${escapeHtml(title)}</h3>
                    <button type="button" class="modal-close" aria-label="Close">&times;</button>
                </div>
                <div class="modal-body">
                    <p style="margin:0;color:var(--text-secondary);">${escapeHtml(message)}</p>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-action="cancel">Cancel</button>
                    <button type="button" class="btn ${danger ? "btn-danger" : "btn-primary"}" data-action="confirm">
                        ${escapeHtml(confirmText)}
                    </button>
                </div>
            </div>
        `;

        const cleanup = (result) => {
            backdrop.remove();
            resolve(result);
        };

        backdrop.querySelector(".modal-close").addEventListener("click", () => cleanup(false));
        backdrop.querySelector('[data-action="cancel"]').addEventListener("click", () => cleanup(false));
        backdrop.querySelector('[data-action="confirm"]').addEventListener("click", () => cleanup(true));
        backdrop.addEventListener("click", (e) => {
            if (e.target === backdrop) cleanup(false);
        });

        document.body.appendChild(backdrop);
    });
}

function initSidebar() {
    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");
    const menuToggle = document.getElementById("menuToggle");
    const closeBtn = document.getElementById("sidebarClose");

    if (!sidebar) return;

    const closeSidebar = () => {
        sidebar.classList.remove("open");
        if (overlay) overlay.classList.remove("open");
    };

    const openSidebar = () => {
        sidebar.classList.add("open");
        if (overlay) overlay.classList.add("open");
    };

    if (menuToggle) menuToggle.addEventListener("click", openSidebar);
    if (closeBtn) closeBtn.addEventListener("click", closeSidebar);
    if (overlay) overlay.addEventListener("click", closeSidebar);

    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") closeSidebar();
    });
}

async function checkApiHealth() {
    const pill = document.getElementById("apiStatusPill");
    const text = document.getElementById("apiStatusText");
    if (!pill || !text) return;

    try {
        await apiRequest("/health");
        pill.className = "api-status-pill online";
        text.textContent = "API Connected";
    } catch (_err) {
        pill.className = "api-status-pill offline";
        text.textContent = "API Offline";
    }
}

document.addEventListener("DOMContentLoaded", () => {
    initSidebar();
    checkApiHealth();
});
