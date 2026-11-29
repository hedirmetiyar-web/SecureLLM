from modules.pii.pii_detector import masquer_pii, masquer_pii_pour_rag

# ══════════════════════════════════════════════════════════════
# COULEURS TERMINAL
# ══════════════════════════════════════════════════════════════
RESET  = "\033[0m"
BOLD   = "\033[1m"
CYAN   = "\033[96m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
BLUE   = "\033[94m"
MAGENTA= "\033[95m"
GREY   = "\033[90m"
WHITE  = "\033[97m"

def sep(char="═", n=62, color=CYAN):
    print(f"{color}{char * n}{RESET}")

def label(tag, valeur, color_tag=CYAN, color_val=WHITE):
    print(f"  {color_tag}{BOLD}{tag:<18}{RESET}{color_val}{valeur}{RESET}")

# ══════════════════════════════════════════════════════════════
# BANNIÈRE
# ══════════════════════════════════════════════════════════════
sep()
print(f"{CYAN}{BOLD}{'TEST INTERACTIF — MODULE 2 — MASQUAGE PII':^62}{RESET}")
print(f"{GREY}{'SecureLLM Platform — pii_detector.py':^62}{RESET}")
sep()
print(f"""
  {CYAN}Ce test affiche pour chaque requête :

  {YELLOW}[masquer_pii]{RESET}
    • Texte original
    • Texte traduit en anglais
    • Texte masqué (anglais)
    • Flag PII détectées

  {GREEN}[masquer_pii_pour_rag]{RESET}
    • Langue détectée
    • Texte anglais masqué
    • Texte retraduit dans la langue originale avec masques

  {GREY}Tape 'exit' pour quitter.{RESET}
""")
sep()

# ══════════════════════════════════════════════════════════════
# BOUCLE INTERACTIVE
# ══════════════════════════════════════════════════════════════
while True:
    print()
    try:
        prompt = input(f"  {BOLD}{CYAN}Requête >{RESET} ").strip()
    except (EOFError, KeyboardInterrupt):
        print(f"\n{GREY}Interruption détectée. Fin du test.{RESET}")
        break

    if prompt.lower() in ("exit", "quit", "q"):
        print(f"\n{GREY}Fin du test PII.{RESET}")
        break

    if not prompt:
        print(f"  {YELLOW}Requête vide — réessayez.{RESET}")
        continue

    # ── BLOC 1 : masquer_pii() ────────────────────────────
    print()
    sep("─", 62, YELLOW)
    print(f"  {YELLOW}{BOLD}BLOC 1 — masquer_pii()  (détection maximale){RESET}")
    sep("─", 62, YELLOW)

    try:
        res = masquer_pii(prompt)

        label("ORIGINAL   :", res['texte_original'],  CYAN,    WHITE)
        label("TRADUIT EN :", res['texte_traduit'],   BLUE,    WHITE)
        label("MASQUÉ     :", res['texte_masque'],    MAGENTA, YELLOW)

        pii_flag = res['modifie']
        flag_str = f"{RED}{'⚠️  OUI — PII détectées et masquées'}{RESET}" \
                   if pii_flag else \
                   f"{GREEN}{'✅  NON — aucune PII détectée'}{RESET}"
        print(f"  {CYAN}{BOLD}{'PII DÉTECTÉES :':<18}{RESET}{flag_str}")

    except Exception as e:
        print(f"  {RED}Erreur masquer_pii() : {e}{RESET}")

    # ── BLOC 2 : masquer_pii_pour_rag() ──────────────────
    print()
    sep("─", 62, GREEN)
    print(f"  {GREEN}{BOLD}BLOC 2 — masquer_pii_pour_rag()  (pipeline complet){RESET}")
    print(f"  {GREY}Traduction → Masquage → Retraduction{RESET}")
    sep("─", 62, GREEN)

    try:
        # Appel interne pour récupérer les étapes intermédiaires
        from deep_translator import GoogleTranslator
        from modules.pii.pii_detector import (
            CompteurAlphabet, masquer_regex,
            masquer_gliner, masquer_presidio
        )

        # Étape 1 : détecter la langue et traduire
        langue_originale = 'fr'
        try:
            translator = GoogleTranslator(source='auto', target='en')
            texte_en_tmp = translator.translate(prompt)
            langue_detectee = translator.source
            if langue_detectee and langue_detectee not in ('auto', 'en'):
                langue_originale = langue_detectee
            texte_en = texte_en_tmp if texte_en_tmp else prompt
        except Exception:
            texte_en = prompt
            langue_originale = 'fr'

        label("LANGUE DÉTECTÉE :", langue_originale.upper(), GREEN, YELLOW)
        label("TRADUIT EN      :", texte_en,                 BLUE,  WHITE)

        # Étape 2 : masquage sur texte anglais
        compteur = CompteurAlphabet()
        texte_masque_en = masquer_regex(texte_en, compteur)
        texte_masque_en = masquer_gliner(texte_masque_en, compteur)
        texte_masque_en = masquer_presidio(texte_masque_en, compteur)

        label("MASQUÉ (EN)     :", texte_masque_en, MAGENTA, YELLOW)

        # Étape 3 : retraduction
        if langue_originale == 'en':
            texte_final = texte_masque_en
            label("RETRADUCTION    :", "(déjà en anglais)", GREEN, GREY)
        else:
            try:
                texte_retraduit = GoogleTranslator(
                    source='en', target=langue_originale
                ).translate(texte_masque_en)
                texte_final = texte_retraduit if texte_retraduit else texte_masque_en
            except Exception as e_retrad:
                texte_final = texte_masque_en
                print(f"  {YELLOW}⚠ Retraduction échouée ({e_retrad}) → texte EN conservé{RESET}")

        label("RETRADUIT (RAG) :", texte_final, GREEN, YELLOW + BOLD)

        # Résumé
        print()
        print(f"  {GREY}→ C'est cette version qui sera envoyée à FAISS + LLM{RESET}")

    except Exception as e:
        print(f"  {RED}Erreur masquer_pii_pour_rag() : {e}{RESET}")

    sep("═", 62, CYAN)