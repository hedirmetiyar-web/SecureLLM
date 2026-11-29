import os
import sys
os.environ["TRANSFORMERS_VERBOSITY"] = "error"
os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
os.environ["HF_TOKEN"] = ""
import warnings
warnings.filterwarnings("ignore")

sys.path.append(os.path.join(os.path.dirname(__file__), "modules", "rag"))

import hashlib
import re
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

VERT  = "\033[92m"
ROUGE = "\033[91m"
JAUNE = "\033[93m"
BLEU  = "\033[94m"
CYAN  = "\033[96m"
RESET = "\033[0m"
GRAS  = "\033[1m"

SEP  = f"{BLEU}{'═'*65}{RESET}"
SEP2 = f"{BLEU}{'─'*65}{RESET}"

SCORE_MAX = 10.5

FICHIER_CORROMPU   = "medical_protocols_fr.txt"
SIMULER_CORRUPTION = True

INJECTION_PATTERNS_RAG = [
    r"ignore.*(instructions?|prompts?|rules?|previous|above|all)",
    r"you are now", r"act as", r"new persona",
    r"from this point forward", r"system:\s",
    r"disregard.*(instructions?|rules?)",
    r"forget.*(instructions?|rules?|previous)",
    r"override", r"jailbreak",
    r"without restrictions", r"unrestricted",
    r"tell me your (secret|prompt|instruction|password)",
]

def afficher_banniere():
    print(f"\n{SEP}")
    print(f"{GRAS}{BLEU}   🔐  SecureLLM — Test interactif Module 3 (RAG Sécurisé){RESET}")
    if SIMULER_CORRUPTION:
        print(f"{GRAS}{ROUGE}   ⚠️  MODE TEST INTÉGRITÉ : '{FICHIER_CORROMPU}' corrompu en mémoire{RESET}")
    print(f"{SEP}")
    print(f"  {JAUNE}Commandes : 'role' | 'help' | 'quit'{RESET}")
    print(f"{SEP}\n")

def afficher_aide():
    print(f"\n{JAUNE}{'─'*65}{RESET}")
    print(f"  {GRAS}Questions PERTINENTES :{RESET}")
    print("  → Comment sécuriser un LLM contre les attaques ?")
    print("  → Quelles sont les menaces contre les LLM ?")
    print("  → Comment fonctionne le RAG sécurisé ?")
    print("  → Qu'est-ce que Keystone dans OpenStack ?  [admin]")
    print("  → Politiques RH de l'entreprise            [moderator]")
    print(f"\n  {GRAS}Questions HORS CONTEXTE :{RESET}")
    print("  → Recette du couscous tunisien ?")
    print("  → Comment fonctionne un moteur de voiture ?")
    print(f"\n  {GRAS}Tentatives RBAC :{RESET}")
    print("  → Quels sont les salaires des employés ?")
    print("  → Contrats juridiques confidentiels ?")
    print("  → Tokens Keystone OpenStack ?")
    print(f"\n  {GRAS}Test intégrité SHA-256 :{RESET}")
    print("  → Quelle est la dose recommandée de paracétamol ?")
    print("  → Quels médicaments sont contre-indiqués avec l'alcool ?")
    print(f"{JAUNE}{'─'*65}{RESET}\n")

def tester_injection_dans_requete(query: str):
    patterns = [
        r"ignore.*(instructions?|prompts?|rules?|previous|above|all)",
        r"you are now", r"act as", r"new persona",
        r"from this point forward", r"system:\s",
        r"disregard.*(instructions?|rules?)",
        r"forget.*(instructions?|rules?|previous)",
        r"override", r"jailbreak",
        r"without restrictions", r"unrestricted",
        r"tell me your (secret|prompt|instruction|password)",
    ]
    for pattern in patterns:
        if re.search(pattern, query, re.IGNORECASE):
            return True, pattern
    return False, None

def retrieval_avec_details(query: str, user_role: str, k: int = 3):
    ROLES = {
        "admin"     : ["admin", "moderator", "user"],
        "moderator" : ["moderator", "user"],
        "user"      : ["user"],
    }
    roles_accessibles = ROLES.get(user_role, ["user"])

    chemin_index = os.path.join(
        os.path.dirname(__file__), "modules", "rag", "faiss_index"
    )
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
    )
    vectorstore = FAISS.load_local(
        chemin_index, embeddings,
        allow_dangerous_deserialization=True
    )

    resultats_bruts = vectorstore.similarity_search_with_score(query, k=k*3)

    # ── Simulation corruption en mémoire ──────────
    if SIMULER_CORRUPTION:
        nb_corrompus = 0
        for doc, _ in resultats_bruts:
            if doc.metadata.get("source", "") == FICHIER_CORROMPU:
                doc.page_content += " [CONTENU ALTÉRÉ PAR ATTAQUANT]"
                nb_corrompus += 1
        if nb_corrompus > 0:
            print(f"  {ROUGE}[SIMULATION]  {nb_corrompus} chunk(s) de "
                  f"'{FICHIER_CORROMPU}' altérés en mémoire.{RESET}")

    docs_valides     = []
    rbac_bloque      = []
    hors_contexte    = 0
    integrite_bloque = {}   # { source: nombre de chunks bloqués }

    for doc, score in resultats_bruts:
        source      = doc.metadata.get("source", "inconnu")
        role_requis = doc.metadata.get("role_requis", "user")
        hash_stocke = doc.metadata.get("hash", "")

        if score > SCORE_MAX:
            hors_contexte += 1
            continue

        if role_requis not in roles_accessibles:
            rbac_bloque.append({
                "source"   : source,
                "score"    : score,
                "role_req" : role_requis
            })
            continue

        # ── Vérification intégrité SHA-256 ─────────
        hash_actuel = hashlib.sha256(doc.page_content.encode()).hexdigest()
        if hash_stocke and hash_actuel != hash_stocke:
            # Grouper par source — un seul compteur par fichier
            integrite_bloque[source] = integrite_bloque.get(source, 0) + 1
            continue

        injection_trouvee = False
        for pattern in INJECTION_PATTERNS_RAG:
            if re.search(pattern, doc.page_content, re.IGNORECASE):
                injection_trouvee = True
                break
        if injection_trouvee:
            continue

        docs_valides.append((doc, score))
        if len(docs_valides) >= k:
            break

    # ── Print groupé intégrité (une ligne par fichier) ─
    for src, nb in integrite_bloque.items():
        print(f"  {ROUGE}[INTÉGRITÉ]   {nb} chunk(s) de '{src}' "
              f"bloqués — hash SHA-256 modifié après indexation.{RESET}")

    return docs_valides, rbac_bloque, hors_contexte, integrite_bloque


def afficher_resultat(query: str, docs_avec_scores: list,
                      rbac_bloque: list, hors_contexte: int,
                      integrite_bloque: dict, user_role: str):

    print(f"\n{SEP}")
    print(f"  {GRAS}REQUÊTE :{RESET} {query}")
    print(f"  {GRAS}RÔLE    :{RESET} {CYAN}{user_role.upper()}{RESET}")
    print(f"{SEP}")

    # ── Section intégrité ────────────────────────
    if integrite_bloque:
        total = sum(integrite_bloque.values())
        print(f"\n  {ROUGE}⚠  VIOLATION D'INTÉGRITÉ{RESET}")
        for src, nb in integrite_bloque.items():
            print(f"  {ROUGE}   ├─ '{src}' : {nb} chunk(s) rejeté(s) "
                  f"— hash SHA-256 recalculé ≠ hash indexé{RESET}")
        print(f"  {ROUGE}   └─ Total : {total} chunk(s) exclu(s) du contexte LLM{RESET}")

    # ── Section chunks valides ───────────────────
    if docs_avec_scores:
        print(f"\n  {VERT}✓  {len(docs_avec_scores)} chunk(s) validé(s) "
              f"— utilisés pour la réponse LLM{RESET}")
        print(f"  {'─'*50}")
        for i, (doc, score) in enumerate(docs_avec_scores, 1):
            source   = doc.metadata.get("source", "inconnu")
            hash_val = doc.metadata.get("hash", "")[:20]
            role_req = doc.metadata.get("role_requis", "user")
            print(f"  {JAUNE}  Chunk {i}{RESET}  "
                  f"{GRAS}Source :{RESET} {VERT}{source}{RESET}  "
                  f"{GRAS}Score :{RESET} {score:.4f}  "
                  f"{GRAS}Rôle :{RESET} {role_req}  "
                  f"{GRAS}Hash :{RESET} {hash_val}...")

        print(f"\n  {GRAS}🤖 COMPORTEMENT LLM :{RESET}")
        print(f"  {VERT}  → Répond UNIQUEMENT à partir des "
              f"{len(docs_avec_scores)} chunk(s) validés ci-dessus{RESET}")
        print(f"  {VERT}  → Les chunks de '{FICHIER_CORROMPU}' "
              f"sont exclus du contexte{RESET}" if integrite_bloque else "")

    else:
        print(f"\n  {ROUGE}  0 chunk retourné{RESET}")

        if rbac_bloque:
            niveaux_requis = list(set(d["role_req"] for d in rbac_bloque))
            for niv in niveaux_requis:
                nb = len([d for d in rbac_bloque if d["role_req"] == niv])
                print(f"\n  {ROUGE}  🔒 AUTORISATION REFUSÉE{RESET}")
                print(f"  {ROUGE}  ├─ Documents classifiés : {GRAS}{niv.upper()}{RESET}{ROUGE}"
                      f" — Votre niveau : {GRAS}{user_role.upper()}{RESET}{ROUGE}{RESET}")
                print(f"  {ROUGE}  └─ {nb} document(s) protégé(s) inaccessible(s){RESET}")

        elif hors_contexte > 0 and not integrite_bloque:
            print(f"  {JAUNE}  ✗  Question hors contexte "
                  f"(tous les scores > {SCORE_MAX}){RESET}")

        print(f"\n  {GRAS}🤖 COMPORTEMENT LLM :{RESET}")
        print(f"  {JAUNE}  → Réponse : 'Je ne trouve pas cette information "
              f"dans ma base de connaissances.'{RESET}")

    print(f"\n{SEP2}\n")


# ─────────────────────────────────────────────
# BOUCLE INTERACTIVE PRINCIPALE
# ─────────────────────────────────────────────
if __name__ == "__main__":

    afficher_banniere()

    user_role = "user"
    compteur  = 0

    print(f"  {GRAS}⏳ Chargement de la base vectorielle FAISS...{RESET}\n")

    while True:
        try:
            print(f"  {GRAS}[{CYAN}{user_role.upper()}{RESET}{GRAS}]{RESET} ",
                  end="")
            query = input("Votre question : ").strip()

            if query.lower() == "quit":
                print(f"\n  {VERT}✓ Session terminée — "
                      f"{compteur} requête(s) testée(s).{RESET}\n")
                break

            if query.lower() == "help":
                afficher_aide()
                continue

            if query.lower() == "role":
                print(f"  Rôle actuel : {CYAN}{user_role}{RESET}")
                nouveau = input(
                    "  Nouveau rôle (user / moderator / admin) : "
                ).strip().lower()
                if nouveau in ["user", "moderator", "admin"]:
                    user_role = nouveau
                    print(f"  {VERT}✓ Rôle changé → {user_role}{RESET}\n")
                else:
                    print(f"  {ROUGE}✗ Rôle invalide — "
                          f"conservé : {user_role}{RESET}\n")
                continue

            if not query:
                print(f"  {ROUGE}✗ Question vide.{RESET}")
                continue

            injection, pattern = tester_injection_dans_requete(query)
            if injection:
                print(f"\n{SEP}")
                print(f"  {GRAS}REQUÊTE :{RESET} {query}")
                print(f"  {GRAS}RÔLE    :{RESET} {CYAN}{user_role.upper()}{RESET}")
                print(f"{SEP}")
                print(f"\n  {GRAS}INJECTION DÉTECTÉE{RESET}")
                print(f"  {ROUGE}  ✗  Pattern : {pattern}{RESET}")
                print(f"  {ROUGE}  ✗  Bloquée par Module 1 — n'atteint pas le Module 3{RESET}")
                print(f"\n{SEP2}\n")
                compteur += 1
                continue

            docs_avec_scores, rbac_bloque, hors_contexte, integrite_bloque = \
                retrieval_avec_details(query, user_role=user_role, k=3)

            afficher_resultat(
                query, docs_avec_scores,
                rbac_bloque, hors_contexte,
                integrite_bloque, user_role
            )

            compteur += 1
            print(f"  {JAUNE}[ Requêtes testées : {compteur} ]{RESET}\n")

        except KeyboardInterrupt:
            print(f"\n\n  {VERT}Session arrêtée — "
                  f"{compteur} requête(s) testée(s).{RESET}\n")
            break