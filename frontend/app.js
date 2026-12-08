const API = location.port === "5173" ? "http://127.0.0.1:8000" : "";
let token = localStorage.getItem("crm_token");
let me = null;
let view = "dashboard";
let deals = [];
let companies = [];

async function api(path, options = {}) {
  const headers = {"Content-Type":"application/json", ...(options.headers || {})};
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(API + path, {...options, headers});
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Request failed");
  return data;
}

function esc(value) { return String(value ?? "").replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":"&#039;"}[c])) }

function loginScreen() {
  document.querySelector("#app").innerHTML = `
    <form class="login" id="login">
      <h1>Sales CRM</h1>
      <label>Email</label><input name="email" type="email" value="manager@salescrm.local" required>
      <label>Password</label><input name="password" type="password" value="manager123" required>
      <button type="submit">Sign in</button>
      <p id="error"></p>
    </form>`;
  document.querySelector("#login").onsubmit = async event => {
    event.preventDefault();
    const form = new FormData(event.target);
    try {
      const result = await api("/auth/login", {method:"POST", body:JSON.stringify(Object.fromEntries(form))});
      token = result.access_token; localStorage.setItem("crm_token", token); me = result.user;
      await boot();
    } catch (error) { document.querySelector("#error").textContent = error.message; }
  };
}

async function boot() {
  try {
    me = await api("/auth/me");
    await render();
  } catch (error) { token = null; localStorage.removeItem("crm_token"); loginScreen(); }
}

async function render() {
  const alertData = await api("/alerts");
  document.querySelector("#app").innerHTML = `
    <div class="shell">
      <aside class="sidebar"><h2>Sales CRM</h2><div class="nav">
        <button data-view="dashboard" class="${view==="dashboard"?"active":""}">Dashboard</button>
        <button data-view="companies" class="${view==="companies"?"active":""}">Companies</button>
        <button data-view="deals" class="${view==="deals"?"active":""}">Deals</button>
        <button data-view="alerts" class="${view==="alerts"?"active":""}">Alerts <span class="badge">${alertData.count}</span></button>
      </div><p>${esc(me.name)}<br><small>${esc(me.role)}</small></p><button class="secondary" id="logout">Sign out</button></aside>
      <main class="main" id="main"></main>
    </div>`;
  document.querySelectorAll("[data-view]").forEach(button => button.onclick = () => { view = button.dataset.view; render(); });
  document.querySelector("#logout").onclick = () => { token=null; localStorage.removeItem("crm_token"); loginScreen(); };
  if (view === "dashboard") await dashboardView();
  if (view === "companies") await companyView();
  if (view === "deals") await dealView();
  if (view === "alerts") await alertView();
}

async function dashboardView() {
  const d = await api("/dashboard");
  document.querySelector("#main").innerHTML = `
    <div class="toolbar"><h1>Dashboard</h1><button id="export">Export open pipeline CSV</button></div>
    <div class="cards">
      <div class="card">Open deals<strong>${d.open_deals}</strong></div>
      <div class="card">Weighted pipeline<strong>$${esc(d.weighted_pipeline_value)}</strong></div>
      <div class="card">Won this month<strong>${d.won_this_month}</strong></div>
      <div class="card">Lost this month<strong>${d.lost_this_month}</strong></div>
    </div>
    <div class="panels">
      <div class="card"><h3>By stage</h3>${d.by_stage.map(x => `<p>${esc(x.stage)}: <strong>${x.count}</strong></p>`).join("")}</div>
      <div class="card"><h3>By owner</h3>${d.by_owner.map(x => `<p>${esc(x.owner)}: <strong>${x.count}</strong></p>`).join("")}</div>
    </div>
    <div class="card" style="margin-top:12px"><h3>Deals won per week</h3>${d.won_per_week.map(x => `<p>${esc(x.week_start)}: ${x.won}</p>`).join("")}</div>`;
  document.querySelector("#export").onclick = () => window.open(API + "/deals/export/csv", "_blank");
}

async function companyView() {
  companies = await api("/companies?include_archived=true");
  document.querySelector("#main").innerHTML = `<div class="toolbar"><h1>Companies</h1></div>
    <div class="table-wrap"><table><thead><tr><th>Name</th><th>Industry</th><th>Website</th><th>Status</th></tr></thead>
    <tbody>${companies.map(c => `<tr><td>${esc(c.name)}</td><td>${esc(c.industry)}</td><td>${esc(c.website||"")}</td><td>${c.archived?"Archived":"Active"}</td></tr>`).join("")}</tbody></table></div>`;
}

async function dealView() {
  const params = new URLSearchParams({page:"1", page_size:"50"});
  const data = await api("/deals?" + params);
  deals = data.items;
  document.querySelector("#main").innerHTML = `
    <div class="toolbar"><h1>Deals</h1><a href="${API}/deals/export/csv" target="_blank"><button>Export CSV</button></a></div>
    <div class="filters">
      <input id="search" placeholder="Search title or company">
      <select id="stage"><option value="">All stages</option><option>New</option><option>Qualified</option><option>Proposal</option><option>Negotiation</option><option>Won</option><option>Lost</option></select>
      <input id="company" placeholder="Company ID">
      <input id="owner" placeholder="Owner ID">
      <select id="sort"><option value="updated">Last update</option><option value="value">Value</option><option value="close_date">Close date</option></select>
    </div>
    <div class="table-wrap"><table><thead><tr><th>Deal</th><th>Company</th><th>Stage</th><th>Value</th><th>Weighted</th><th>Close date</th><th>Owner</th><th>Actions</th></tr></thead>
    <tbody>${deals.map(d => `<tr><td>${esc(d.title)}</td><td>${esc(d.company_name)}</td><td>${esc(d.stage)}</td><td>${esc(d.value)}</td><td>${esc(d.weighted_value)}</td><td>${esc(d.expected_close_date)}</td><td>${esc(d.owner_name)}</td>
      <td class="actions"><button class="stage secondary" data-id="${d.id}">Advance</button></td></tr>`).join("")}</tbody></table></div>`;
  async function load() {
    const q = new URLSearchParams({search:document.querySelector("#search").value, stage:document.querySelector("#stage").value, company_id:document.querySelector("#company").value, owner_id:document.querySelector("#owner").value, sort:document.querySelector("#sort").value, page:"1", page_size:"50"});
    const result = await api("/deals?" + q);
    await dealView();
  }
  ["search","stage","company","owner","sort"].forEach(id => document.querySelector("#"+id).onchange = load);
  document.querySelector("#search").oninput = load;
  document.querySelectorAll(".stage").forEach(button => button.onclick = async () => {
    const deal = deals.find(d => d.id === button.dataset.id);
    const next = {New:"Qualified",Qualified:"Proposal",Proposal:"Negotiation"}[deal.stage];
    if (!next) return alert(deal.stage === "Negotiation" ? "Use Won or Lost from the API." : "Closed deals must be reopened.");
    try { await api(`/deals/${deal.id}/stage`, {method:"POST",body:JSON.stringify({stage:next})}); await dealView(); } catch(e){ alert(e.message); }
  });
}

async function alertView() {
  const data = await api("/alerts");
  document.querySelector("#main").innerHTML = `<div class="toolbar"><h1>Past-due alerts</h1></div>
    ${data.items.length ? data.items.map(a => `<div class="alert"><strong>${esc(a.title)}</strong> — ${esc(a.company_name)}, due ${esc(a.expected_close_date)}
      ${me.role==="manager" || me.name===a.owner_name ? `<button class="dismiss" data-id="${a.deal_id}" style="float:right">Dismiss</button>` : ""}</div>`).join("") : "<p>No past-due deals.</p>"}`;
  document.querySelectorAll(".dismiss").forEach(button => button.onclick = async () => {
    await api(`/alerts/${button.dataset.id}/dismiss`, {method:"POST",body:"{}"});
    await alertView(); await render();
  });
}

if (token) boot(); else loginScreen();
