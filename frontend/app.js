const API_BASE = "/api";
const STATUS_OPTIONS = ["Available", "Deployed", "Maintenance", "Faulty"];
const STATUS_BADGE = {
  Available: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
  Deployed: "bg-cyan-500/20 text-cyan-300 border-cyan-500/40",
  Maintenance: "bg-amber-500/20 text-amber-300 border-amber-500/40",
  Faulty: "bg-rose-500/20 text-rose-300 border-rose-500/40",
};

let items = [];
let token = localStorage.getItem("eyerov_token") || "";

const tbody = document.getElementById("equipment-tbody");
const wsBadge = document.getElementById("ws-status");
const authBtn = document.getElementById("auth-btn");
const loginModal = document.getElementById("login-modal");

function updateAuthUI() {
  authBtn.textContent = token ? "Logout (operator)" : "Operator Login";
}

function authHeaders() {
  const h = { "Content-Type": "application/json" };
  if (token) h["Authorization"] = `Bearer ${token}`;
  return h;
}

function requireAuth(res) {
  if (res.status === 401) {
    loginModal.classList.remove("hidden");
    return false;
  }
  return true;
}

function renderTable() {
  if (items.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" class="px-4 py-6 text-center text-slate-500">No equipment found.</td></tr>`;
    return;
  }
  tbody.innerHTML = items.map(item => `
    <tr class="hover:bg-slate-800/40 transition">
      <td class="px-4 py-3 font-mono text-slate-400">#${item.id}</td>
      <td class="px-4 py-3 font-medium">${escapeHtml(item.name)}</td>
      <td class="px-4 py-3 text-slate-300">${escapeHtml(item.type)}</td>
      <td class="px-4 py-3">
        <select data-id="${item.id}" class="status-select text-xs px-2.5 py-1 rounded border bg-slate-950 ${STATUS_BADGE[item.status] || ""}">
          ${STATUS_OPTIONS.map(s => `<option value="${s}" ${s === item.status ? "selected" : ""}>${s}</option>`).join("")}
        </select>
      </td>
      <td class="px-4 py-3 text-xs text-slate-400">${new Date(item.updated_at).toLocaleString()}</td>
      <td class="px-4 py-3 text-right">
        <button data-id="${item.id}" class="delete-btn text-xs px-2.5 py-1 rounded bg-rose-500/15 hover:bg-rose-500/30 text-rose-300 border border-rose-500/30">
          Delete
        </button>
      </td>
    </tr>
  `).join("");
}

function escapeHtml(str) {
  return String(str).replace(/[&<>"']/g, m => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
}

async function fetchEquipment() {
  const res = await fetch(`${API_BASE}/equipment`);
  items = await res.json();
  renderTable();
}

function connectWebSocket() {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${proto}://${location.host}/ws/equipment`);

  ws.onopen = () => {
    wsBadge.textContent = "Live Sync Connected";
    wsBadge.className = "text-xs px-2.5 py-1 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/40";
  };

  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.event === "created") {
      items.push(msg.item);
    } else if (msg.event === "updated") {
      const idx = items.findIndex(i => i.id === msg.item.id);
      if (idx !== -1) items[idx] = msg.item;
    } else if (msg.event === "deleted") {
      items = items.filter(i => i.id !== msg.item_id);
    }
    renderTable();
  };

  ws.onclose = () => {
    wsBadge.textContent = "Reconnecting...";
    wsBadge.className = "text-xs px-2.5 py-1 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/40";
    setTimeout(connectWebSocket, 2000);
  };
}

// Add Equipment
document.getElementById("add-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const res = await fetch(`${API_BASE}/equipment`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({
      name: document.getElementById("item-name").value.trim(),
      type: document.getElementById("item-type").value.trim(),
      status: document.getElementById("item-status").value,
    }),
  });
  if (!requireAuth(res)) return;
  if (res.ok) e.target.reset();
});

// Status Change & Delete Delegation
tbody.addEventListener("change", async (e) => {
  if (!e.target.classList.contains("status-select")) return;
  const id = e.target.dataset.id;
  const res = await fetch(`${API_BASE}/equipment/${id}`, {
    method: "PATCH",
    headers: authHeaders(),
    body: JSON.stringify({ status: e.target.value }),
  });
  if (!requireAuth(res)) renderTable();
});

tbody.addEventListener("click", async (e) => {
  if (!e.target.classList.contains("delete-btn")) return;
  const id = e.target.dataset.id;
  const res = await fetch(`${API_BASE}/equipment/${id}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  requireAuth(res);
});

// Auth Modal Handlers
authBtn.addEventListener("click", () => {
  if (token) {
    token = "";
    localStorage.removeItem("eyerov_token");
    updateAuthUI();
  } else {
    loginModal.classList.remove("hidden");
  }
});

document.getElementById("cancel-login").addEventListener("click", () => loginModal.classList.add("hidden"));

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const body = new URLSearchParams({
    username: document.getElementById("login-user").value,
    password: document.getElementById("login-pass").value,
  });
  const res = await fetch(`${API_BASE}/auth/login`, { method: "POST", body });
  if (!res.ok) return alert("Invalid credentials");
  const data = await res.json();
  token = data.access_token;
  localStorage.setItem("eyerov_token", token);
  loginModal.classList.add("hidden");
  updateAuthUI();
});

updateAuthUI();
fetchEquipment();
connectWebSocket();