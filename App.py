import hashlib
import json
import math
import os
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import streamlit as st

# -----------------------------
# Config UI
# -----------------------------
st.set_page_config(
    page_title="AISCA Demo — Agent Sémantique & Génératif",
    page_icon="🧠",
    layout="wide",
)

# -----------------------------
# Optional: SBERT (if installed)
# -----------------------------
def _try_load_sbert():
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer
    except Exception:
        return None

SentenceTransformer = _try_load_sbert()

@st.cache_resource(show_spinner=False)
def load_embedding_model():
    """
    Charge SBERT si dispo, sinon fallback TF-IDF (moins "sémantique" mais démo OK).
    """
    if SentenceTransformer is not None:
        return ("sbert", SentenceTransformer("all-MiniLM-L6-v2"))
    else:
        # fallback TF-IDF
        from sklearn.feature_extraction.text import TfidfVectorizer
        return ("tfidf", TfidfVectorizer(stop_words="english", max_features=5000))

def cosine_sim_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a_norm = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-12)
    b_norm = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-12)
    return a_norm @ b_norm.T

# -----------------------------
# Demo referential (Cinema)
# -----------------------------
GENRES = [
    "Action", "Aventure", "Drame", "Comédie", "Thriller",
    "Science-Fiction", "Romance", "Horreur", "Animation", "Fantasy"
]

MOODS = ["Sombre", "Inspirant", "Feel-good", "Intense", "Mystérieux", "Émouvant", "Épique", "Bizarre"]

THEMES = [
    "quête identitaire", "vengeance", "amitié", "survie", "enquête",
    "dystopie", "voyage temporel", "triangle amoureux", "complot", "rédemption"
]

def _synthetic_synopsis(title: str, mood: str, theme: str) -> str:
    return (
        f"{title} est une histoire {mood.lower()} centrée sur une {theme}. "
        f"Le récit mêle tension, décisions morales et rebondissements, avec une progression narrative "
        f"qui met l'accent sur les émotions et les conséquences."
    )

def generate_demo_referential(n: int = 70, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(1, n + 1):
        g = rng.choice(GENRES, size=rng.integers(1, 3), replace=False).tolist()
        mood = rng.choice(MOODS)
        theme = rng.choice(THEMES)
        year = int(rng.integers(1995, 2025))
        director = f"Réalisateur {rng.integers(1, 35)}"
        title = f"Film {i:03d}"
        keywords = ", ".join(sorted(set(g + [mood, theme])))
        desc = _synthetic_synopsis(title, mood, theme)

        rows.append({
            "FilmID": i,
            "Titre": title,
            "Année": year,
            "Réalisateur": director,
            "Genres": g,
            "Mood": mood,
            "Thème": theme,
            "Keywords": keywords,
            "Description": desc
        })
    return pd.DataFrame(rows)

@st.cache_data(show_spinner=False)
def load_referential() -> pd.DataFrame:
    return generate_demo_referential(n=70)

# -----------------------------
# Embeddings cache
# -----------------------------
@st.cache_data(show_spinner=False)
def embed_referential(texts: List[str]) -> Tuple[str, np.ndarray]:
    backend, model = load_embedding_model()
    if backend == "sbert":
        emb = model.encode(texts, normalize_embeddings=False, show_progress_bar=False)
        return backend, np.asarray(emb, dtype=np.float32)
    else:
        # tfidf
        X = model.fit_transform(texts)
        return backend, X.toarray().astype(np.float32)

def embed_user(texts: List[str], referential_texts: List[str]) -> Tuple[str, np.ndarray]:
    backend, model = load_embedding_model()
    if backend == "sbert":
        emb = model.encode(texts, normalize_embeddings=False, show_progress_bar=False)
        return backend, np.asarray(emb, dtype=np.float32)
    else:
        # tfidf uses same vectorizer: need fit on referential + user for consistent space
        from sklearn.feature_extraction.text import TfidfVectorizer
        vectorizer = TfidfVectorizer(stop_words="english", max_features=5000)
        X = vectorizer.fit_transform(referential_texts + texts)
        Xr = X[:len(referential_texts)].toarray().astype(np.float32)
        Xu = X[len(referential_texts):].toarray().astype(np.float32)
        # return user embeddings, but we also need referential in same space
        return ("tfidf_refit", (Xr, Xu))

# -----------------------------
# GenAI (simulée + cache)
# -----------------------------
CACHE_PATH = "genai_cache.json"

def _load_cache() -> Dict[str, str]:
    if os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def _save_cache(cache: Dict[str, str]) -> None:
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

def genai_explain_simulated(user_profile: str, top3: pd.DataFrame) -> str:
    """
    Sortie "GenAI" simulée (style pro) + caching local.
    """
    payload = (user_profile + "||" + "||".join(top3["Titre"].tolist())).encode("utf-8")
    key = hashlib.sha256(payload).hexdigest()

    cache = _load_cache()
    if key in cache:
        return cache[key]

    # Simulated executive summary
    lines = []
    lines.append("### Synthèse (génération simulée)")
    lines.append("Votre description indique une recherche d’un film aligné sur vos émotions, votre rythme souhaité et vos préférences de genres.")
    lines.append("Les recommandations ci-dessous sont classées selon une affinité globale combinant :")
    lines.append("- similarité sémantique (sens du texte) ;")
    lines.append("- cohérence avec vos préférences (genres/mood).")
    lines.append("")
    lines.append("**Pourquoi ces films ?**")
    for i, row in top3.iterrows():
        lines.append(f"- **{row['Titre']}** : ambiance **{row['Mood']}**, thème **{row['Thème']}**, genres **{', '.join(row['Genres'])}**. "
                     f"Correspondance forte avec votre intention exprimée.")
    lines.append("")
    lines.append("**Conseil** : si vous voulez un résultat encore plus précis, ajoutez 1–2 éléments : époque, réalisateur apprécié, et 2 émotions recherchées.")
    out = "\n".join(lines)

    cache[key] = out
    _save_cache(cache)
    return out

# -----------------------------
# Scoring
# -----------------------------
def genre_match_score(item_genres: List[str], user_prefs: Dict[str, int]) -> float:
    # prefs 1..5 -> normalize 0..1
    vals = []
    for g in item_genres:
        v = user_prefs.get(g, 3)
        vals.append((v - 1) / 4)
    return float(np.mean(vals)) if vals else 0.5

def build_user_query(free_text: str, guided: Dict[str, str]) -> str:
    parts = [free_text.strip()]
    for k, v in guided.items():
        if v and v.strip():
            parts.append(f"{k}: {v.strip()}")
    return " | ".join([p for p in parts if p])

def compute_recommendations(
    df: pd.DataFrame,
    user_query: str,
    user_genre_prefs: Dict[str, int],
    w_sem: float = 0.70,
    w_genre: float = 0.30
) -> pd.DataFrame:
    ref_texts = (df["Description"] + " Keywords: " + df["Keywords"]).tolist()

    backend_ref, ref_emb = embed_referential(ref_texts)

    # user embedding
    backend_user, user_emb = embed_user([user_query], ref_texts)

    if backend_user == "tfidf_refit":
        Xr, Xu = user_emb
        sims = cosine_sim_matrix(Xu, Xr)[0]  # (n,)
    else:
        sims = cosine_sim_matrix(user_emb, ref_emb)[0]

    sims = np.clip(sims, -1, 1)
    sims01 = (sims + 1) / 2  # normalize -1..1 -> 0..1 (for nicer UI)

    g_scores = np.array([genre_match_score(gs, user_genre_prefs) for gs in df["Genres"]], dtype=np.float32)

    final = w_sem * sims01 + w_genre * g_scores

    out = df.copy()
    out["Score_Sémantique"] = sims01
    out["Score_Genres"] = g_scores
    out["Score_Final"] = final
    out = out.sort_values("Score_Final", ascending=False).reset_index(drop=True)
    return out

# -----------------------------
# UI Components
# -----------------------------
def pill(text: str):
    st.markdown(
        f"""
        <span style="
            display:inline-block;
            padding:6px 10px;
            border-radius:999px;
            background: rgba(255, 0, 102, 0.08);
            border: 1px solid rgba(255, 0, 102, 0.18);
            color:#c2185b;
            font-weight:600;
            margin-right:6px;
            margin-bottom:6px;
            font-size:12px;
        ">{text}</span>
        """,
        unsafe_allow_html=True
    )

def header_card():
    st.markdown(
        """
        <div style="
            padding:18px 18px 14px 18px;
            border-radius:18px;
            border:1px solid rgba(0,0,0,0.08);
            background: linear-gradient(135deg, rgba(255,0,102,0.08), rgba(0,0,0,0.00));
        ">
            <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;">
                <div>
                    <div style="font-size:22px;font-weight:800;">🧠 AISCA Demo — Agent Sémantique & Génératif</div>
                    <div style="opacity:0.8;margin-top:6px;">
                        Simulation complète : questionnaire hybride → embeddings (SBERT si dispo) → similarité cosinus → scoring → Top 3 + synthèse.
                    </div>
                </div>
                <div style="
                    padding:10px 12px;border-radius:14px;
                    border:1px solid rgba(0,0,0,0.08);
                    background:white;
                    font-weight:700;
                ">
                    🎬 Thème démo : Cinéma
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

# -----------------------------
# Main App
# -----------------------------
header_card()
st.write("")

df = load_referential()

with st.sidebar:
    st.markdown("### ⚙️ Paramètres")
    st.caption("Ajuste la pondération du score et simule l’architecture AISCA.")
    w_sem = st.slider("Poids Similarité sémantique", 0.0, 1.0, 0.70, 0.05)
    w_genre = 1.0 - w_sem
    st.write(f"Poids Genres (auto) : **{w_genre:.2f}**")

    st.markdown("---")
    st.markdown("### 📚 Référentiel")
    st.caption("Démo générée (70 films). Tu peux remplacer par ton dataset réel plus tard.")
    st.metric("Nombre d’entrées", len(df))

    st.markdown("---")
    st.markdown("### 🧩 Backend embeddings")
    backend, _ = load_embedding_model()
    if backend == "sbert":
        pill("SBERT local ✅")
        st.caption("SentenceTransformer(all-MiniLM-L6-v2)")
    else:
        pill("Fallback TF-IDF ⚠️")
        st.caption("Installe sentence-transformers pour le vrai sémantique.")

st.markdown("## 1) Questionnaire (hybride)")

colA, colB = st.columns([1.2, 0.8], gap="large")

with colA:
    with st.container(border=True):
        st.markdown("### ✍️ Description libre")
        free_text = st.text_area(
            "Décris le film que tu veux (ambiance, émotions, rythme, thèmes…).",
            placeholder="Ex: Je veux un film sombre et mystérieux, avec une enquête, du suspense, et une tension psychologique...",
            height=140
        )

        st.markdown("### 🧭 Questions guidées")
        g1 = st.text_input("Mood recherché (ex: intense, feel-good, émouvant…)", placeholder="Ex: intense, mystérieux")
        g2 = st.text_input("Éléments narratifs (ex: enquête, dystopie, voyage temporel…)", placeholder="Ex: enquête, complot")
        g3 = st.text_input("Période / style (ex: années 2000, moderne, vintage…)", placeholder="Ex: moderne")
        guided = {
            "Mood": g1,
            "Narratif": g2,
            "Style/Période": g3
        }

with colB:
    with st.container(border=True):
        st.markdown("### 🎚️ Préférences par genre (Likert)")
        st.caption("1 = pas du tout / 5 = beaucoup")
        user_genre_prefs = {}
        for g in GENRES:
            user_genre_prefs[g] = st.slider(g, 1, 5, 3)

        st.markdown("### ✅ Contrôle d’entrée")
        user_query = build_user_query(free_text, guided)
        if len(user_query.split()) < 5:
            st.warning("Ta description est courte. (Dans AISCA, option GenAI = enrichir si < 5 mots.)")
        st.caption("Texte réellement envoyé au moteur sémantique :")
        st.code(user_query if user_query else "(vide)")

st.write("")
run = st.button("🚀 Lancer l’analyse sémantique & recommander", use_container_width=True)

if run:
    if not user_query.strip():
        st.error("Ajoute au moins une description libre ou une réponse guidée.")
        st.stop()

    with st.spinner("Analyse en cours (embeddings + similarité + scoring)…"):
        recs = compute_recommendations(df, user_query, user_genre_prefs, w_sem=w_sem, w_genre=w_genre)

    top3 = recs.head(3).copy()
    top10 = recs.head(10).copy()

    st.markdown("## 2) Résultats")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Top 1 — Score", f"{top3.loc[0,'Score_Final']:.3f}")
    c2.metric("Top 1 — Similarité", f"{top3.loc[0,'Score_Sémantique']:.3f}")
    c3.metric("Top 1 — Genres", f"{top3.loc[0,'Score_Genres']:.3f}")
    c4.metric("Référentiel", f"{len(df)} entrées")

    left, right = st.columns([1.2, 0.8], gap="large")

    with left:
        with st.container(border=True):
            st.markdown("### 🏆 Top 3 recommandations")
            for idx, row in top3.iterrows():
                st.markdown(f"#### #{idx+1} — {row['Titre']} ({row['Année']})")
                cols = st.columns([0.55, 0.45])
                with cols[0]:
                    st.write(row["Description"])
                    st.caption(f"Réalisateur : {row['Réalisateur']}")
                with cols[1]:
                    pill(f"Mood: {row['Mood']}")
                    pill(f"Thème: {row['Thème']}")
                    for gg in row["Genres"]:
                        pill(gg)
                    st.write("")
                    st.progress(float(row["Score_Final"]))
                    st.caption(f"Score final: {row['Score_Final']:.3f} | Sémantique: {row['Score_Sémantique']:.3f} | Genres: {row['Score_Genres']:.3f}")

                st.divider()

        with st.container(border=True):
            st.markdown("### 📋 Top 10 (table)")
            show = top10[["Titre", "Année", "Mood", "Thème", "Genres", "Score_Final", "Score_Sémantique", "Score_Genres"]].copy()
            show["Genres"] = show["Genres"].apply(lambda x: ", ".join(x))
            st.dataframe(show, use_container_width=True, hide_index=True)

    with right:
        with st.container(border=True):
            st.markdown("### 📊 Scores (Top 10)")
            chart_df = top10[["Titre", "Score_Final", "Score_Sémantique", "Score_Genres"]].set_index("Titre")
            st.bar_chart(chart_df, use_container_width=True)

        with st.container(border=True):
            st.markdown("### 🧭 Profil genres (utilisateur vs top3)")
            # user prefs normalize 0..1
            user_vec = np.array([(user_genre_prefs[g] - 1) / 4 for g in GENRES], dtype=np.float32)
            # top3 genre presence average
            top3_vec = np.zeros(len(GENRES), dtype=np.float32)
            for _, row in top3.iterrows():
                for gg in row["Genres"]:
                    top3_vec[GENRES.index(gg)] += 1
            top3_vec = top3_vec / max(1, len(top3))
            radar = pd.DataFrame({"Utilisateur": user_vec, "Top3": top3_vec}, index=GENRES)
            st.line_chart(radar, use_container_width=True)

        with st.container(border=True):
            st.markdown("### 🧾 Synthèse (GenAI simulée + cache)")
            profile_for_genai = f"UserQuery: {user_query}\nPrefs: {user_genre_prefs}"
            st.markdown(genai_explain_simulated(profile_for_genai, top3))

st.markdown("---")
with st.expander("🔎 Voir le référentiel démo (extrait)"):
    tmp = df.copy()
    tmp["Genres"] = tmp["Genres"].apply(lambda x: ", ".join(x))
    st.dataframe(tmp.head(20), use_container_width=True, hide_index=True)
