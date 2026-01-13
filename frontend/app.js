const API_BASE = "http://127.0.0.1:8000";

// Compétences (checkbox)
const skills = [
  "Analyse de données",
  "Nettoyage / préparation des données",
  "Visualisation / dashboards",
  "Bases de données / SQL",
  "Machine Learning",
  "Pipelines / ETL",
  "Qualité / gouvernance des données",
];

// Render checkboxes
function renderCheckboxes(containerId, items, namePrefix){
  const container = document.getElementById(containerId);
  container.innerHTML = "";
  items.forEach((label, idx) => {
    const id = `${namePrefix}_${idx}`;
    const div = document.createElement("div");
    div.className = "field";
    div.innerHTML = `
      <label class="inline" style="margin:0;">
        <input type="checkbox" id="${id}" />
        <span>${label}</span>
      </label>
    `;
    container.appendChild(div);
  });
}

// Get checked values
function getChecked(items, namePrefix){
  return items.filter((_, idx) => document.getElementById(`${namePrefix}_${idx}`).checked);
}

// Status message
function setStatus(msg, type){
  const el = document.getElementById("statusMsg");
  el.className = `status ${type || ""}`.trim();
  el.textContent = msg;
}

// Bind range badges
function bindRangeBadges(){
  document.querySelectorAll('input[type="range"]').forEach((r) => {
    const badge = document.querySelector(`.badge[data-for="${r.id}"]`);
    const update = () => { if (badge) badge.textContent = r.value; };
    r.addEventListener("input", update);
    update();
  });
}

// Toggle "Autre" field (generic)
function toggleOtherField(selectId, otherInputId){
  const select = document.getElementById(selectId);
  const other = document.getElementById(otherInputId);
  if (!select || !other) return;

  if (select.value === "Autre") {
    other.style.display = "block";
    other.required = true;
  } else {
    other.style.display = "none";
    other.required = false;
    other.value = "";
  }
}

// POST JSON
async function postJSON(path, payload){
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data?.error || `HTTP ${res.status}`;
    throw new Error(msg);
  }
  return data;
}

// Init
document.addEventListener("DOMContentLoaded", () => {
  renderCheckboxes("skillsCheckboxes", skills, "skill");
  bindRangeBadges();

  // Toggle "Autre" fields for status + sector
  document.getElementById("status").addEventListener("change", () => {
    toggleOtherField("status", "status_other");
  });
  document.getElementById("sector").addEventListener("change", () => {
    toggleOtherField("sector", "sector_other");
  });

  // Initial state
  toggleOtherField("status", "status_other");
  toggleOtherField("sector", "sector_other");

  // Submit handler
  document.getElementById("aiscaForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const submitBtn = document.getElementById("submitBtn");
    submitBtn.disabled = true;

    try{
      if (!document.getElementById("consent").checked){
        setStatus("Tu dois accepter le stockage local pour envoyer.", "err");
        submitBtn.disabled = false;
        return;
      }

      // Resolve status (Autre -> input)
      const statusSelected = document.getElementById("status").value;
      const statusFinal = (statusSelected === "Autre")
        ? document.getElementById("status_other").value.trim()
        : statusSelected;

      // Resolve sector (Autre -> input)
      const sectorSelected = document.getElementById("sector").value;
      const sectorFinal = (sectorSelected === "Autre")
        ? document.getElementById("sector_other").value.trim()
        : sectorSelected;

      // Build payload
      const payload = {
        meta: {
          theme: "AISCA – Orientation métiers data (court)",
          submitted_at: new Date().toISOString(),
        },
        profile: {
          status: statusFinal,
          sector: sectorFinal,
          role_or_goal: document.getElementById("role").value.trim(),
        },
        skills: getChecked(skills, "skill"),
        tools_likert: {
          sql: Number(document.getElementById("likert_sql").value),
          python: Number(document.getElementById("likert_python").value),
          excel: Number(document.getElementById("likert_excel").value),
          bi: Number(document.getElementById("likert_bi").value),
          ml: Number(document.getElementById("likert_ml").value),
        },
        free_text: document.getElementById("description").value.trim()
      };

      // Validation
      if (!statusSelected){
        setStatus("Merci de sélectionner ton statut/métier.", "err");
        submitBtn.disabled = false;
        return;
      }
      if (statusSelected === "Autre" && !statusFinal){
        setStatus("Merci de préciser ton métier/statut dans le champ 'Autre'.", "err");
        submitBtn.disabled = false;
        return;
      }
      if (!sectorSelected){
        setStatus("Merci de sélectionner un secteur.", "err");
        submitBtn.disabled = false;
        return;
      }
      if (sectorSelected === "Autre" && !sectorFinal){
        setStatus("Merci de préciser le secteur dans le champ 'Autre'.", "err");
        submitBtn.disabled = false;
        return;
      }
      if (!payload.profile.role_or_goal){
        setStatus("Merci de remplir ton rôle/objectif.", "err");
        submitBtn.disabled = false;
        return;
      }
      if (payload.skills.length === 0){
        setStatus("Merci de choisir au moins 1 compétence.", "err");
        submitBtn.disabled = false;
        return;
      }
      if (!payload.free_text){
        setStatus("Merci d’écrire quelques phrases sur ce que tu aimes faire dans la data.", "err");
        submitBtn.disabled = false;
        return;
      }

      setStatus("Envoi en cours...", "");

      const res = await postJSON("/submit", payload);
      setStatus(`✅ Envoyé ! Sauvegardé côté serveur : ${res.saved_path}`, "ok");

    }catch(err){
      setStatus(`❌ Erreur: ${err.message}`, "err");
    }finally{
      submitBtn.disabled = false;
    }
  });
});
