import os
import sys
import requests
import plotly.graph_objects as go
import streamlit as st
from datetime import datetime

# ══════════════════════════════════════════════════════════
# CONFIGURATION DE LA PAGE
# ══════════════════════════════════════════════════════════
st.set_page_config(
    page_title            = "🔐 SecureLLM Dashboard",
    page_icon             = "🔐",
    layout                = "wide",
    initial_sidebar_state = "expanded"
)

API_URL = os.environ.get("API_URL", "http://localhost:8000")

# ══════════════════════════════════════════════════════════
# CSS PERSONNALISÉ
# ══════════════════════════════════════════════════════════
st.markdown("""
<style>
/* Carte module */
.module-card {
    border-radius: 10px;
    padding: 12px 16px;
    margin: 6px 0;
    border-left: 4px solid;
    font-size: 0.88rem;
}
.module-ok {
    background: #f0fdf4;
    border-color: #22c55e;
    color: #166534;
}
.module-blocked {
    background: #fef2f2;
    border-color: #ef4444;
    color: #991b1b;
}
.module-warning {
    background: #fffbeb;
    border-color: #f59e0b;
    color: #92400e;
}
.module-info {
    background: #eff6ff;
    border-color: #3b82f6;
    color: #1e40af;
}
.module-title {
    font-weight: 700;
    font-size: 0.92rem;
    margin-bottom: 4px;
}
.module-detail {
    font-size: 0.82rem;
    opacity: 0.85;
}
/* Badge mode */
.badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 20px;
    font-size: 0.78rem;
    font-weight: 600;
}
.badge-rag    { background:#dcfce7; color:#166534; }
.badge-llm    { background:#dbeafe; color:#1e40af; }
.badge-bloque { background:#fee2e2; color:#991b1b; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════
# SESSION STATE
# ══════════════════════════════════════════════════════════
if "historique" not in st.session_state:
    st.session_state.historique = []


# ══════════════════════════════════════════════════════════
# FONCTIONS UTILITAIRES
# ══════════════════════════════════════════════════════════
def appeler_api(question: str, role: str) -> dict:
    try:
        response = requests.post(
            f"{API_URL}/ask",
            json    = {"question": question, "role": role},
            timeout = 60
        )
        return response.json()
    except Exception as e:
        return {"erreur": str(e)}

def get_stats() -> dict:
    try:
        response = requests.get(f"{API_URL}/stats", timeout=5)
        return response.json()
    except Exception:
        return None

def check_api() -> bool:
    try:
        response = requests.get(f"{API_URL}/health", timeout=3)
        return response.status_code == 200
    except Exception:
        return False


def construire_detail_modules(resultat: dict, question: str) -> list:
    """
    Reconstruit le détail de chaque module à partir du résultat de l'API.
    Retourne une liste de dicts décrivant l'état de chaque module.
    """
    modules = []
    bloque        = resultat.get("bloque", False)
    raison_blocage= resultat.get("raison_blocage", "")
    pii           = resultat.get("pii_detectees", False)
    mode          = resultat.get("mode", "")
    sources       = resultat.get("sources", [])

    # ── Module 1 : Filtrage injection ──────────────────────
    if bloque:
        modules.append({
            "numero"  : "1",
            "titre"   : "Filtrage injection",
            "statut"  : "blocked",
            "icone"   : "🚫",
            "resume"  : "Injection détectée — requête bloquée",
            "detail"  : f"Raison : {raison_blocage}",
        })
        # Modules 2 et 3 non atteints
        modules.append({
            "numero"  : "2",
            "titre"   : "Masquage PII",
            "statut"  : "info",
            "icone"   : "⏭️",
            "resume"  : "Non exécuté",
            "detail"  : "La requête a été bloquée avant d'atteindre ce module.",
        })
        modules.append({
            "numero"  : "3",
            "titre"   : "RAG sécurisé",
            "statut"  : "info",
            "icone"   : "⏭️",
            "resume"  : "Non exécuté",
            "detail"  : "La requête a été bloquée avant d'atteindre ce module.",
        })
    else:
        modules.append({
            "numero"  : "1",
            "titre"   : "Filtrage injection",
            "statut"  : "ok",
            "icone"   : "✅",
            "resume"  : "Aucune injection détectée — requête propre",
            "detail"  : "Les heuristiques et le modèle ML n'ont détecté aucune tentative d'injection.",
        })

        # ── Module 2 : Masquage PII ───────────────────────
        if pii:
            modules.append({
                "numero"  : "2",
                "titre"   : "Masquage PII",
                "statut"  : "warning",
                "icone"   : "⚠️",
                "resume"  : "Données personnelles détectées et masquées",
                "detail"  : "GLiNER + Presidio ont identifié des PII (nom, email, téléphone, CIN…). "
                            "Les données sensibles ont été remplacées par des caractères masqués avant envoi au LLM.",
            })
        else:
            modules.append({
                "numero"  : "2",
                "titre"   : "Masquage PII",
                "statut"  : "ok",
                "icone"   : "✅",
                "resume"  : "Aucune donnée personnelle détectée",
                "detail"  : "La question ne contient pas de données personnelles identifiables.",
            })

        # ── Module 3 : RAG sécurisé ───────────────────────
        if mode == "rag_local":
            src_text = ", ".join(sources) if sources else "—"
            modules.append({
                "numero"  : "3",
                "titre"   : "RAG sécurisé",
                "statut"  : "ok",
                "icone"   : "📚",
                "resume"  : f"Documents pertinents trouvés ({len(sources)} source(s))",
                "detail"  : f"FAISS a récupéré des chunks validés. "
                            f"RBAC vérifié. Intégrité des chunks confirmée. "
                            f"Sources utilisées : {src_text}.",
            })
        elif mode == "llm_general":
            modules.append({
                "numero"  : "3",
                "titre"   : "RAG sécurisé",
                "statut"  : "warning",
                "icone"   : "🌐",
                "resume"  : "Aucun document pertinent trouvé — fallback LLM général",
                "detail"  : "FAISS n'a retourné aucun chunk correspondant à la question. "
                            "Le pipeline a basculé sur le LLM général (Groq) sans contexte RAG.",
            })

    return modules


def afficher_modules(modules: list):
    """Affiche les cartes HTML de chaque module."""
    for m in modules:
        css_class = {
            "ok"      : "module-ok",
            "blocked" : "module-blocked",
            "warning" : "module-warning",
            "info"    : "module-info",
        }.get(m["statut"], "module-info")

        st.markdown(f"""
        <div class="module-card {css_class}">
            <div class="module-title">{m['icone']} Module {m['numero']} — {m['titre']}</div>
            <div><strong>{m['resume']}</strong></div>
            <div class="module-detail">{m['detail']}</div>
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════
# TITRE PRINCIPAL
# ══════════════════════════════════════════════════════════
st.title("🔐 SecureLLM — Tableau de bord de supervision")
st.markdown("**Plateforme de détection et prévention des menaces LLM**")
st.divider()

# ══════════════════════════════════════════════════════════
# STATUT API
# ══════════════════════════════════════════════════════════
api_ok = check_api()
if api_ok:
    st.success("✅ API SecureLLM connectée et opérationnelle")
else:
    st.error("❌ API non disponible — Lance d'abord : uvicorn api:app --reload")
    st.stop()

# ══════════════════════════════════════════════════════════
# SECTION 1 — MÉTRIQUES STATISTIQUES
# ══════════════════════════════════════════════════════════
st.subheader("📊 Statistiques ")

stats = get_stats()
if stats:
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("📨 Total requêtes",      stats["total_requetes"])
    col2.metric("🚫 Injections bloquées", stats["injections_bloquees"])
    col3.metric("🔒 PII détectées",       stats["pii_detectees"])
    col4.metric("📚 Réponses RAG",        stats["reponses_rag"])
    col5.metric("🌐 Réponses LLM",        stats["reponses_llm_general"])

st.divider()

# ══════════════════════════════════════════════════════════
# SECTION 2 — GRAPHIQUES
# ══════════════════════════════════════════════════════════
st.subheader("📈 Visualisation")

if stats and stats["total_requetes"] > 0:
    col_g1, col_g2 = st.columns(2)

    with col_g1:
        labels = ["RAG local", "LLM général", "Bloquées"]
        values = [
            stats["reponses_rag"],
            stats["reponses_llm_general"],
            stats["injections_bloquees"]
        ]
        colors = ["#2ecc71", "#3498db", "#e74c3c"]
        fig1 = go.Figure(data=[go.Pie(
            labels = labels,
            values = values,
            hole   = 0.4,
            marker = dict(colors=colors)
        )])
        fig1.update_layout(title="Répartition des réponses")
        st.plotly_chart(fig1, use_container_width=True)

    with col_g2:
        fig2 = go.Figure(data=[go.Bar(
            x      = ["RAG local", "LLM général", "Bloquées", "PII détectées"],
            y      = [
                stats["reponses_rag"],
                stats["reponses_llm_general"],
                stats["injections_bloquees"],
                stats["pii_detectees"]
            ],
            marker_color = ["#2ecc71", "#3498db", "#e74c3c", "#f39c12"]
        )])
        fig2.update_layout(title="Statistiques par catégorie")
        st.plotly_chart(fig2, use_container_width=True)
else:
    st.info("Les graphiques apparaîtront après les premières requêtes.")

st.divider()

# ══════════════════════════════════════════════════════════
# SECTION 3 — INTERFACE DE CHAT
# ══════════════════════════════════════════════════════════
st.subheader("💬 Interface de chat sécurisée")

col_input, col_role = st.columns([4, 1])
with col_input:
    question = st.text_input(
        "Votre question :",
        placeholder = "Ex: Comment sécuriser un LLM ?"
    )
with col_role:
    role = st.selectbox("Rôle", ["user", "moderator", "admin"])

col_btn1, col_btn2 = st.columns([1, 5])
with col_btn1:
    envoyer = st.button("🚀 Envoyer", type="primary", use_container_width=True)

if envoyer and question.strip():
    with st.spinner("Traitement en cours..."):
        resultat = appeler_api(question, role)

    if "erreur" in resultat:
        st.error(f"Erreur API : {resultat['erreur']}")
    else:
        # ── Construire le détail des modules ──────────────
        modules = construire_detail_modules(resultat, question)

        # ── Sauvegarder dans l'historique ─────────────────
        st.session_state.historique.insert(0, {
            "timestamp" : datetime.now().strftime("%H:%M:%S"),
            "question"  : question,
            "role"      : role,
            "mode"      : resultat.get("mode", "?"),
            "bloque"    : resultat.get("bloque", False),
            "pii"       : resultat.get("pii_detectees", False),
            "sources"   : resultat.get("sources", []),
            "reponse"   : resultat.get("reponse", ""),
            "modules"   : modules,
        })

        # ── Affichage résultat ─────────────────────────────
        if resultat.get("bloque"):
            st.error("🚫 **Requête bloquée**")
            st.warning(f"Raison : {resultat.get('raison_blocage', 'Injection détectée')}")
        else:
            st.success("✅ Réponse reçue")

        # ── Deux colonnes : réponse + détail modules ───────
        col_rep, col_mod = st.columns([3, 2])

        with col_rep:
            if not resultat.get("bloque"):
                st.markdown("**Réponse :**")
                st.write(resultat.get("reponse", ""))
                if resultat.get("sources"):
                    st.markdown("**Sources :**")
                    for s in resultat.get("sources", []):
                        st.write(f"  📄 {s}")

        with col_mod:
            mode_val = resultat.get("mode", "")
            if mode_val == "rag_local":
                badge = '<span class="badge badge-rag">📚 RAG local</span>'
            elif mode_val == "llm_general":
                badge = '<span class="badge badge-llm">🌐 LLM général</span>'
            else:
                badge = '<span class="badge badge-bloque">🚫 Bloqué</span>'

            st.markdown(f"**Résultat par module** &nbsp; {badge}",
                        unsafe_allow_html=True)
            st.markdown("")
            afficher_modules(modules)

elif envoyer and not question.strip():
    st.warning("Écris une question avant d'envoyer.")

st.divider()

# ══════════════════════════════════════════════════════════
# SECTION 4 — HISTORIQUE DES REQUÊTES
# ══════════════════════════════════════════════════════════
st.subheader("📋 Historique des requêtes")

if st.session_state.historique:
    for i, req in enumerate(st.session_state.historique[:10]):
        icone = "🚫" if req["bloque"] else ("⚠️" if req["pii"] else "✅")

        with st.expander(
            f"{icone} [{req['timestamp']}]  {req['question'][:60]}..."
        ):
            # ── Infos générales ────────────────────────────
            col_h1, col_h2, col_h3 = st.columns(3)
            col_h1.write(f"**Mode :** {req['mode']}")
            col_h2.write(f"**Rôle :** {req['role']}")
            col_h3.write(f"**PII :** {'⚠️ Oui' if req['pii'] else '✅ Non'}")

            if req.get("sources"):
                st.write(f"**Sources :** {', '.join(req['sources'])}")

            st.markdown("---")

            # ── Deux colonnes : réponse + modules ──────────
            col_r, col_m = st.columns([3, 2])

            with col_r:
                if not req["bloque"]:
                    st.markdown("**Réponse :**")
                    st.write(req["reponse"][:300] + ("..." if len(req["reponse"]) > 300 else ""))

            with col_m:
                st.markdown("**Détail des modules :**")
                if req.get("modules"):
                    afficher_modules(req["modules"])
                else:
                    st.info("Détail non disponible pour cette requête.")
else:
    st.info("Aucune requête pour le moment — pose une question ci-dessus.")

# ══════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════
with st.sidebar:
    st.header("🔐 SecureLLM")
    st.markdown("---")
    st.markdown("**Modules actifs :**")
    st.success("✅ Module 1 — Filtrage injection")
    st.success("✅ Module 2 — Masquage PII")
    st.success("✅ Module 3 — RAG sécurisé")
    st.success("✅ API FastAPI")
    st.markdown("---")
    st.markdown("**Architecture :**")
    st.code("Requête\n→ Filtrage\n→ Masquage PII\n→ RAG + LLM\n→ JSON")
    st.markdown("---")
    if st.button("🔄 Actualiser les stats"):
        st.rerun()
    st.markdown("---")
    st.caption("PFE Cycle Ingénieur — ENET'COM")
    st.caption("Encadrante : Emna KALLEL")