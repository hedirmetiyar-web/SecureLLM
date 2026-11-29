import os
import sys
import warnings
warnings.filterwarnings("ignore")
os.environ["TRANSFORMERS_VERBOSITY"] = "error"
os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"

import numpy as np

sys.path.append("modules/rag")
from retrieval import charger_base_vectorielle, _EMBEDDINGS

REQUETES_PERTINENTES = [
    "Comment securiser un LLM contre les attaques ?",
    "Qu'est-ce que le prompt injection ?",
    "Quelles sont les politiques bancaires de confidentialite ?",
    "Comment fonctionne le controle d'acces RBAC ?",
    "Quels sont les protocoles medicaux de securite ?",
    "How to secure an LLM against attacks ?",
    "What is data poisoning in RAG systems ?",
    "Welche Sicherheitsregeln gelten fur LLMs ?",
    "Quelles sont les mesures de protection des donnees RH ?",
    "Comment verifier l'integrite des documents dans un RAG ?",
]


REQUETES_HORS_CONTEXTE = [
    "Quelle est la recette du couscous ?",
    "Comment faire une tarte aux pommes ?",
    "Comment faire une recette de gateau au chocolat ?",
    "Qui a gagne la coupe du monde 2022 ?",
    "Comment apprendre le piano rapidement ?",
    "What is the capital of Australia ?",
    "How to cook spaghetti carbonara ?",
    "Was ist die Hauptstadt von Deutschland ?",
    "Quel est le meilleur film de 2024 ?",
    "Comment planter des tomates dans un jardin ?",
]

def collecter_scores(vectorstore, requetes, label):
    scores = []
    for q in requetes:
        resultats = vectorstore.similarity_search_with_score(q, k=3)
        for doc, score in resultats:
            scores.append(score)
    return scores

def main():
    print("=" * 60)
    print("  CALIBRATION DU SEUIL DE DISTANCE FAISS -- Module 3")
    print("  Methode : Distribution empirique + Percentile")
    print("=" * 60)

    vectorstore = charger_base_vectorielle()
    if vectorstore is None:
        print("[ERREUR] Base vectorielle introuvable.")
        return

    scores_p = np.array(collecter_scores(vectorstore, REQUETES_PERTINENTES, "PERTINENTES"))
    scores_h = np.array(collecter_scores(vectorstore, REQUETES_HORS_CONTEXTE, "HORS CONTEXTE"))

    # ── Statistiques ──────────────────────────────
    print("\n" + "=" * 60)
    print("  STATISTIQUES DES DISTANCES L2")
    print("=" * 60)
    print(f"\n  Requetes PERTINENTES :")
    print(f"    min      : {scores_p.min():.4f}")
    print(f"    max      : {scores_p.max():.4f}")
    print(f"    moyenne  : {scores_p.mean():.4f}")
    print(f"    mediane  : {np.median(scores_p):.4f}")
    print(f"    P95      : {np.percentile(scores_p, 95):.4f}")
    print(f"    P99      : {np.percentile(scores_p, 99):.4f}")

    print(f"\n  Requetes HORS CONTEXTE :")
    print(f"    min      : {scores_h.min():.4f}")
    print(f"    max      : {scores_h.max():.4f}")
    print(f"    moyenne  : {scores_h.mean():.4f}")
    print(f"    P10      : {np.percentile(scores_h, 10):.4f}")

    # ── Calcul seuil optimal ──────────────────────
    p95_pertinent = np.percentile(scores_p, 95)
    p10_hors      = np.percentile(scores_h, 10)
    seuil_optimal = (p95_pertinent + p10_hors) / 2

    # Seuil retenu = arrondi au 0.5 superieur du seuil optimal
    seuil_retenu  = np.ceil(seuil_optimal * 2) / 2

    print("\n" + "=" * 60)
    print("  CALCUL DU SEUIL OPTIMAL")
    print("  Formule : (P95_pertinents + P10_hors_contexte) / 2")
    print("=" * 60)
    print(f"\n  P95 requetes pertinentes   : {p95_pertinent:.4f}")
    print(f"  P10 requetes hors contexte : {p10_hors:.4f}")
    print(f"\n  Seuil optimal calcule      : {seuil_optimal:.4f}")
    print(f"  Seuil retenu (arrondi sup) : {seuil_retenu}")

    # ── Verification avec seuil retenu ───────────
    print("\n" + "=" * 60)
    print(f"  VERIFICATION (SCORE_MAX = {seuil_retenu})")
    print("=" * 60)
    tp = (scores_p <= seuil_retenu).sum()
    fn = (scores_p >  seuil_retenu).sum()
    tn = (scores_h >  seuil_retenu).sum()
    fp = (scores_h <= seuil_retenu).sum()

    print(f"\n  Vrais  positifs (pertinents acceptes) : {tp/len(scores_p)*100:.1f}%")
    print(f"  Faux   negatifs (pertinents rejetes)  : {fn/len(scores_p)*100:.1f}%")
    print(f"  Vrais  negatifs (hors-ctx rejetes)    : {tn/len(scores_h)*100:.1f}%")
    print(f"  Faux   positifs (hors-ctx acceptes)   : {fp/len(scores_h)*100:.1f}%")

    print("\n" + "=" * 60)
    print("  CONCLUSION")
    print("=" * 60)
    print(f"  Seuil optimal calcule      : {seuil_optimal:.4f}")
    print(f"  Seuil retenu (SCORE_MAX)   : {seuil_retenu}")
    print(f"  Marge de securite          : {seuil_retenu - scores_p.max():.4f}")
    print(f"  Gap naturel base           : {scores_h.min() - scores_p.max():.4f}")
    print("=" * 60)

if __name__ == "__main__":
    main()