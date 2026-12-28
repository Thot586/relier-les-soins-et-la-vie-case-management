#!/usr/bin/env python3
"""Contrôle un cours.json : forme, renvois, tirets, longueur des phrases, volume."""
import json, re, sys, unicodedata
PIECES = {"balance", "boussole", "cadenas", "cubes", "entretien", "calendrier", "rouages", "loupe", "connaissances", "telephone"}
SCHEMAS = {"etapes": "items", "comparaison": "colonnes", "pour100": "n", "niveaux": "items",
           "frise": "items", "reseau": "autour", "tableau": "lignes"}
REFUS = r"plutôt que|\betc\b|n['’]hésitez pas|il est important de|en résumé|schizophrènes?\b|\bbipolaires\b"
err, avis = [], []


def phrases(t):
    return [p for p in re.split(r"(?<=[.!?…])\s+", t.strip()) if p]


def mots(p):
    return len([m for m in re.split(r"[\s\u00a0]+", p) if re.search(r"\w", m)])


def texte(t, ou, maxi=15, simple=True):
    if not isinstance(t, str) or not t.strip():
        err.append(f"{ou} : texte vide"); return
    for c in t:
        if c in "\u2014\u2013" or (unicodedata.category(c) in ("Cc", "Cf")):
            err.append(f"{ou} : caractère interdit {unicodedata.name(c, hex(ord(c)))}"); break
    if "'" in t: err.append(f"{ou} : apostrophe droite")
    if re.search(r"[^\u00a0\u202f\s] ?(?<!\u00a0)[:?!»](?=\s|$)", t) and re.search(r"(?<![\u00a0\u202f])[?!»:](?=\s|$)", t):
        err.append(f"{ou} : espace insécable manquante : {t[:50]}")
    if re.search(REFUS, t, re.I): err.append(f"{ou} : formule refusée : {t[:70]}")
    if simple:
        if re.search(r"[();]", t): err.append(f"{ou} : parenthèse ou point-virgule : {t[:60]}")
        if "%" in t: err.append(f"{ou} : pourcentage : {t[:60]}")
        if re.search(r"\b(nous|on)\b", t, re.I): err.append(f"{ou} : nous ou on : {t[:60]}")
    for p in phrases(t):
        if mots(p) > maxi: err.append(f"{ou} : {mots(p)} mots (maximum {maxi}) : {p[:80]}")
        elif simple and mots(p) > 12: avis.append(f"{ou} : {mots(p)} mots : {p[:80]}")


def main(chemin):
    d = json.load(open(chemin, encoding="utf-8"))
    src, cites = d["sources"], set()

    def cite(ids, ou, requis=True):
        if requis and not ids: err.append(f"{ou} : aucune source")
        for i in ids or []:
            cites.add(i)
            if i not in src: err.append(f"{ou} : source inconnue {i}")
    for k in ("titre", "sous_titre", "public"): texte(d[k], k)
    if d["piece"] not in PIECES: err.append("pièce inconnue")
    for c in d["chapitres"]:
        o = c["id"]
        texte(c["titre"], o)
        if c["piece"] not in PIECES: err.append(f"{o} : pièce inconnue")
        for x in c["objectifs"]: texte(x, o + "/objectif")
        if not 1 <= len(c["messages"]) <= 3: err.append(f"{o} : 3 messages au plus")
        for x in c["messages"]: texte(x, o + "/message")
        if len({v["reponse"] for v in c["vrai_faux"]}) < 2: err.append(f"{o} : vrai ou faux non mélangé")
        for v in c["vrai_faux"]:
            texte(v["affirmation"], o + "/vf"); texte(v["explication"], o + "/vf"); cite(v["sources"], o + "/vf")
        for k in ("situation", "suite", "issue", "incertain"):
            for x in c["cas"][k]: texte(x, f"{o}/cas/{k}")
        texte(c["cas"]["question"], o + "/cas")
        for champ in ("question", "reprise"):
            texte(c.get(champ), o + "/" + champ)
        for champ in ("titre", "question_suite", "activite", "piste"):
            texte(c["cas"].get(champ), o + "/cas/" + champ)
        cite(c["cas"].get("sources"), o + "/cas")
        if not 5 <= len(c["ecrans"]) <= 7: avis.append(f"{o} : {len(c['ecrans'])} écrans")
        nb = 0
        for n, e in enumerate(c["ecrans"], 1):
            oo = f"{o}/écran {n}"
            texte(e["titre"], oo + "/titre")
            if mots(e["titre"]) > 10: err.append(f"{oo} : titre de {mots(e['titre'])} mots")
            for x in e["texte"]: texte(x, oo)
            if sum(len(phrases(x)) for x in e["texte"]) > 5: err.append(f"{oo} : plus de 5 phrases")
            s = e.get("schema")
            if s:
                nb += 1
                if s["type"] not in SCHEMAS or SCHEMAS[s["type"]] not in s: err.append(f"{oo} : schéma mal formé")

                def parcourt(v):
                    if isinstance(v, str): texte(v, oo + "/schéma")
                    elif isinstance(v, list): [parcourt(x) for x in v]
                    elif isinstance(v, dict): [parcourt(x) for k, x in v.items() if k != "type"]
                parcourt(s)
            for k in ("detail", "critique"):
                if e.get(k):
                    for x in e[k]["texte"]: texte(x, f"{oo}/{k}", 26, False)
            if e.get("critique") and e["critique"]["force"] not in (1, 2, 3, 4): err.append(f"{oo} : force")
            cite(e["sources"], oo)
        if nb * 2 < len(c["ecrans"]): err.append(f"{o} : trop peu de schémas")
        p = c.get("pratique")
        if p:
            texte(p["titre"], o + "/pratique")
            if len(p["items"]) != 3: err.append(f"{o}/pratique : 3 moments attendus")
            cite(p["sources"], o + "/pratique")
            for x in p["items"]:
                # Une phrase à dire garde le ton de la parole : « on » et « nous » y sont permis.
                texte(x["dire"], o + "/pratique/dire", 20, False)
                if not re.fullmatch(r"«[\u00a0 ].+[\u00a0 ]»", x["dire"]): err.append(f"{o}/pratique : phrase sans guillemets : {x['dire'][:50]}")
                if mots(x["dire"]) < 8: err.append(f"{o}/pratique : phrase trop courte pour servir : {x['dire']}")
                for y in (x["moment"], x["pourquoi"], x["bloque"]["si"], x["bloque"]["alors"]): texte(y, o + "/pratique")
        for q in c["quiz"]:
            texte(q["question"], o + "/quiz"); texte(q["explication"], o + "/quiz"); cite(q["sources"], o + "/quiz")
            for x in q["choix"]: texte(x, o + "/quiz")
            if not 0 <= q["bonne"] < len(q["choix"]): err.append(f"{o} : bonne réponse")
        if len(c["quiz"]) > 1 and len({q["bonne"] for q in c["quiz"]}) < 2: err.append(f"{o} : bonnes réponses à la même place")
    quiz = [q for c in d["chapitres"] for q in c["quiz"]]
    extremites = {"court": 0, "long": 0}
    for q in quiz:
        tailles = [len(proposition) for proposition in q["choix"]]
        bonne = q["bonne"]
        if not 0 <= bonne < len(tailles) or tailles.count(tailles[bonne]) != 1:
            continue
        if tailles[bonne] == min(tailles):
            extremites["court"] += 1
        if tailles[bonne] == max(tailles):
            extremites["long"] += 1
    for sens, total in extremites.items():
        if total * 5 > len(quiz) * 3:
            avis.append(f"quiz : choix juste seul le plus {sens} dans {total} questions sur {len(quiz)}")
    tout = json.dumps(d["chapitres"], ensure_ascii=False).lower()
    for t, x in d["glossaire"].items():
        texte(x, "glossaire/" + t)
        if t.lower() not in tout: avis.append(f"glossaire : « {t} » absent du cours")
    for i, s in src.items():
        if i not in cites: err.append(f"source jamais citée : {i}")
        if not str(s.get("url", "")).startswith("https://"): err.append(f"source sans adresse https : {i}")
        if re.search("[\u2014]", s["apa"]): err.append(f"tiret cadratin dans la source {i}")
    for x in err: print("ERREUR", x)
    for x in avis: print("avis  ", x)
    print(f"{len(err)} erreurs, {len(avis)} avis")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
