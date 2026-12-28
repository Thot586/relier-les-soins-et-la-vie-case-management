#!/usr/bin/env python3
"""Fabrique index.html à partir de cours.json et de images/. Python seul, rien à installer.

    python3 outils/construire.py            écrit index.html, un fichier qui contient tout
"""
import base64
import hashlib
import html
import json
import math
import pathlib
import re
import sys
import unicodedata

ICI = pathlib.Path(__file__).resolve().parent
RACINE = ICI.parent
SOCLE = RACINE / "vendor" / "socle"
E = lambda t: html.escape(t, quote=True)
FORCES = {1: "Preuve faible", 2: "Preuve limitée", 3: "Preuve bonne", 4: "Preuve solide"}
AVIS = '<p class="droit">Page de droit, pas encore relue par un juriste.</p>'
OUI = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 13 4.5 4.5L19 7"/></svg>'
NON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>'


def fleche(d):
    return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{d}"/></svg>'


def ancre(t):
    """Un nom d'adresse stable : sans accents ni signes."""
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().lower()).strip("-")


LOUPE = fleche("M11 4a7 7 0 1 0 0 14a7 7 0 1 0 0-14M16.2 16.2 21 21")


def champ(ou, label):
    """Un bouton à l'aspect d'un champ : il ouvre la recherche, où l'on écrit."""
    return f'<button type="button" class="lx-champ cherchefaux" data-cherche="{ou}" aria-haspopup="dialog">{LOUPE}<span>{label}</span></button>'


def module(nom, ajout=""):
    """Un module du socle écrit dans la page : sans « export », le fichier du socle reste tel quel."""
    return '<script type="module">' + re.sub(r"(?m)^export ", "", (SOCLE / nom).read_text("utf-8")) + ajout + "</script>"


def tete(titre, dit, explication):
    """La tête d'une fenêtre (naviguer.css du socle) : le titre, « i », « Fermer ». Puis ce que dit « i »."""
    return (f'<div class="fenetre-tete">{titre}<button type="button" class="lx-touche lx-touche--petite fenetre-info" aria-expanded="false" aria-controls="{dit}"><span>Qu’est-ce que c’est ?</span></button>'
            f'<button type="button" class="lx-touche lx-touche--petite fenetre-fermer">Fermer</button></div><p id="{dit}" class="fenetre-dit" hidden>{E(explication)}</p>')


def insecables(o):
    """Pose les espaces insécables du français, pour qu'un signe ne parte pas seul à la ligne."""
    if isinstance(o, dict):
        return {k: insecables(v) for k, v in o.items()}
    if isinstance(o, list):
        return [insecables(v) for v in o]
    return re.sub(r" (?=[:;?!»%€])|(?<=«) ", "\u00a0", o) if isinstance(o, str) else o


def socle_intact():
    """Chaque fichier de la copie du socle doit suivre son manifeste. Une copie ne se modifie pas à la main."""
    attendus = json.loads((SOCLE / "manifeste.json").read_text("utf-8"))["fichiers"]
    vus = {f.relative_to(SOCLE).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest() for f in SOCLE.rglob("*") if f.is_file() and f.name != "manifeste.json"}
    faux = sorted(n for n in attendus.keys() | vus.keys() if attendus.get(n) != vus.get(n))
    if faux:
        sys.exit("vendor/socle ne suit pas son manifeste : " + ", ".join(faux))


def polices(page):
    """Les polices du socle, écrites dans la page. Le latin étendu n'entre que si un caractère de la page le demande."""
    faces = re.findall(r"@font-face \{[^}]*\}", (SOCLE / "polices" / "polices.css").read_text("utf-8"))

    def couvre(face):
        bornes = [[int(x, 16) for x in p.strip()[2:].split("-")] for p in re.search(r"unicode-range: ([^;]+);", face)[1].split(",")]
        return {c for c in set(page) if any(b[0] <= ord(c) <= b[-1] for b in bornes)}

    latin = set().union(*(couvre(x) for x in faces if "latin-ext" not in x))
    fichier = lambda m: "url(data:font/woff2;base64," + base64.b64encode((SOCLE / "polices" / m[1]).read_bytes()).decode() + ") format('woff2')"
    licence = "/* Jost, copyright 2020 The Jost Project Authors. Atkinson Hyperlegible Next, copyright 2020-2024 The Atkinson Hyperlegible Next Project Authors. SIL Open Font License 1.1 : https://openfontlicense.org */\n"
    return licence + "".join(re.sub(r"url\(\./([^)]+)\) format\('woff2-variations'\)", fichier, x) + "\n" for x in faces if "latin-ext" not in x or couvre(x) - latin)


class Cours:
    def __init__(self, d, alts):
        self.d, self.alts, self.vues, self.posees = d, alts, [], set()
        self.gloss = sorted(d["glossaire"].items(), key=lambda x: -len(x[0]))

    def texte(self, t, deja=None):
        """Échappe, puis relie chaque mot du glossaire, une fois par diapositive."""
        pris = []
        for mot, sens in self.gloss:
            if deja is None or mot in deja:
                continue
            m = re.search(r"(?<![\w’-])" + re.escape(mot) + r"(?![\w-])", t, 0 if mot.isupper() else re.I)
            if m and not any(a < m.end() and m.start() < b for a, b, *_ in pris):
                pris.append((m.start(), m.end(), mot, sens))
                deja.add(mot)
        out, i = "", 0
        for a, b, mot, sens in sorted(pris):
            out += E(t[i:a]) + f'<button type="button" class="mot" aria-haspopup="dialog" data-t="{E(mot)}" data-d="{E(sens)}">{E(t[a:b])}</button>'
            i = b
        return out + E(t[i:])

    def ps(self, ts, deja):
        return "".join(f"<p>{self.texte(t, deja)}</p>" for t in ts)

    @staticmethod
    def titre(t):
        """« Sujet : précision » s'affiche sur 2 lignes. Le deux-points reste pour le lecteur d'écran."""
        sujet, _, suite = t.partition("\u00a0: ")
        return E(sujet) + (f'<span class="cache">\u00a0: </span><span class="suite">{E(suite[0].upper() + suite[1:])}</span>' if suite else "")

    def image(self, nom, alt, classe=""):
        f = RACINE / "images" / f"{nom}-480.webp"
        # Une image qui revient n'est écrite qu'une fois : page.js la recopie, la page reste légère.
        source = f'data-copie="{f.stem}"'
        if f.stem not in self.posees:
            self.posees.add(f.stem)
            source = f'data-piece="{f.stem}" src="data:image/webp;base64,{base64.b64encode(f.read_bytes()).decode()}"'
        return f'<img{classe} alt="{E(alt)}" width="480" height="480" {source}>'

    def piece(self, nom):
        image = self.image(nom, self.alts[nom], ' class="piece"')
        return f'<span class="niche lx-niche">{image}</span>'

    def court(self, i):
        s = self.d["sources"][i]
        if s.get("court"):
            return s["court"]
        m = re.match(r"(.+?)\s*\(((?:s\. ?d\.|\d{4})[a-z]?)", s["apa"])
        if not m:
            return s["apa"][:50]
        noms = re.findall(r"([^,&]+?),\s*(?:[A-ZÉÈ]\.[- ]?)+", m[1])
        noms = [n.strip(" .…") for n in noms]
        a = m[1].strip(" .") if not noms else noms[0] if len(noms) == 1 else f"{noms[0]} et {noms[1]}" if len(noms) == 2 else f"{noms[0]} et al."
        return f"{a}, {m[2]}"

    def avis(self, ids, droit=False):
        """Signale les pages de droit en attente de relecture juridique."""
        contient_droit = droit or any(self.d["sources"][i].get("droit") for i in ids)
        return AVIS if self.d.get("juriste") == "à relire" and contient_droit else ""

    def sources(self, ids, droit=False, avertissement=True):
        """Place chaque citation près du passage qu'elle étaye."""
        vus = list(dict.fromkeys(ids))
        droit = self.avis(vus, droit) if avertissement else ""
        if not vus:
            return droit
        liens = " ; ".join(f'<a href="{E(self.d["sources"][i]["url"])}" target="_blank" rel="noopener">{E(self.court(i))}</a>' for i in vus)
        return f'<p class="src">{"Source" if len(vus) == 1 else "Sources"}\u00a0: {liens}</p>{droit}'

    def vue(self, ident, partie, lieu, corps, classe=""):
        self.vues.append(f'<section class="vue {classe}" id="{E(ident)}" data-partie="{E(partie)}" data-lieu="{E(lieu)}">{corps}</section>')

    def schema(self, s, deja, sources):
        t, k = lambda x: self.texte(x, deja), s["type"]
        if k == "etapes":
            c = '<ol class="et">' + "".join(f'<li><span class="num lx-medaillon">{i}</span><h3>{t(x["titre"])}</h3>' + (f'<p>{t(x["texte"])}</p>' if x.get("texte") else "") + "</li>" for i, x in enumerate(s["items"], 1)) + "</ol>"
        elif k == "comparaison":
            c = '<ul class="cmp">' + "".join(f'<li class="lx-creux"><h3>{t(x["titre"])}</h3><ul class="puces">' + "".join(f"<li>{t(y)}</li>" for y in x["items"]) + "</ul></li>" for x in s["colonnes"]) + "</ul>"
        elif k == "pour100":
            c = '<div class="p100" aria-hidden="true">' + "".join(f'<i{" class=o" if i < s["n"] else ""}></i>' for i in range(100)) + f'</div><p>{t(s["legende"])}</p><p>{t(s["reste"])}</p>'
        elif k == "niveaux":
            n = len(s["items"])
            c = f'<ol class="niv" style="--n:{n};--pas:{min(9, 40 // n)}%">' + "".join(f'<li class="lx-creux" style="--i:{i}"><h3>{t(x["titre"])}</h3>' + (f'<p>{t(x["texte"])}</p>' if x.get("texte") else "") + "</li>" for i, x in enumerate(s["items"])) + "</ol>"
        elif k == "frise":
            c = '<ol class="fr">' + "".join(f'<li><b>{E(x["date"])}</b><p>{t(x["texte"])}</p></li>' for x in s["items"]) + "</ol>"
        elif k == "reseau":
            n, pts = len(s["autour"]), []
            for i in range(n):
                a = -math.pi / 2 + 2 * math.pi * i / n + (math.pi / 4 if n == 4 else 0)
                pts.append((50 + (36 if n == 5 else 33) * math.cos(a), 50 + 40 * math.sin(a)))
            c = '<div class="res"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">' + "".join(f'<line x1="50" y1="50" x2="{x:.1f}" y2="{y:.1f}"/>' for x, y in pts) + f'</svg><div class="c lx-plaque">{E(s["centre"])}</div><ul>' + "".join(f'<li class="lx-creux" style="--x:{x:.1f}%;--y:{y:.1f}%">{t(v)}</li>' for v, (x, y) in zip(s["autour"], pts)) + "</ul></div>"
        else:
            c = '<div class="tab"><table><thead><tr>' + "".join(f'<th scope="col">{E(x)}</th>' for x in s["entetes"]) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f'<td data-t="{E(s["entetes"][i])}">{t(x)}</td>' for i, x in enumerate(li)) + "</tr>" for li in s["lignes"]) + "</tbody></table></div>"
        return f'<figure class="sch lx-carte"><figcaption>{E(s["titre"])}</figcaption>{c}{sources}</figure>'

    def replis(self, e, deja):
        r = ""
        if e.get("detail"):
            r += f'<details class="lx-carte"><summary>{E(e["detail"]["titre"])}</summary><div>{self.ps(e["detail"]["texte"], deja)}</div></details>'
        if e.get("critique"):
            f = e["critique"]["force"]
            r += f'<details class="lx-carte"><summary>{FORCES[f]}<span class="force" role="img" aria-label="{f} sur 4">' + "".join(f'<i{" class=o" if i < f else ""}></i>' for i in range(4)) + f'</span></summary><div>{self.ps(e["critique"]["texte"], deja)}</div></details>'
        return r

    def chapitre(self, i, c):
        ident, lieu = c["id"], f'{i}. {c["titre"]}'
        sur = f'<p class="sur">Chapitre {i}</p>'
        v = lambda s, corps, classe="": self.vue(f"{ident}-{s}" if s else ident, ident, lieu, corps, classe)
        plan = "".join(f'<li><a class="lx-carte lx-carte--touche" href="#{E(x["id"])}"{" aria-current=true" if x is c else ""}><b class="lx-medaillon">{k}</b>{E(x["titre"])}</a></li>' for k, x in enumerate(self.d["chapitres"], 1))
        entete = f'<p class="chapitre-question">{E(c.get("question", ""))}</p>' if c.get("question") else ""
        obj = "".join(f"<li>{E(x)}</li>" for x in c["objectifs"])
        v("", f'<div class="duo"><div>{sur}<h2 tabindex="-1">{E(c["titre"])}</h2>{entete}<h3 style="margin-top:1.1em">Après ce chapitre, vous pourrez\u00a0:</h3><ul class="puces">{obj}</ul></div>{self.piece(c["piece"])}</div><ol class="chaps">{plan}</ol>', "ouv")
        v("vf", f'{sur}<h2 tabindex="-1">Vrai ou faux\u00a0?</h2><ol class="grille vf seul">' + "".join(f'<li class="carte lx-carte"><p>{E(x["affirmation"])}</p></li>' for x in c["vrai_faux"]) + "</ol>")
        deja = set()
        v("vf-reponses", f'{sur}<h2 tabindex="-1">Vrai ou faux\u00a0: les réponses</h2><ol class="grille vf">' + "".join(f'<li class="carte lx-carte {"vrai" if x["reponse"] else "faux"}"><p class="etiq lx-creux{"" if x["reponse"] else " lx-creux--garde"}">{OUI + "Vrai" if x["reponse"] else NON + "Faux"}</p><h3>{E(x["affirmation"])}</h3><p>{self.texte(x["explication"], deja)}</p>{self.sources(x["sources"], avertissement=False)}</li>' for x in c["vrai_faux"]) + "</ol>" + self.avis([s for x in c["vrai_faux"] for s in x["sources"]], c.get("droit")))
        k = c["cas"]
        titre_cas = E(k.get("titre", "La situation"))
        relire = f'<p class="cas-retour"><a href="#{E(ident)}-cas">Relire la situation</a></p>'
        v("cas", f'<p class="sur">Chapitre {i} · Situation fictive</p><h2 tabindex="-1">{titre_cas}</h2><div class="txt">{self.ps(k["situation"], set())}</div><p class="filet">{E(k["question"])}</p>', "cas")
        coupe = math.ceil(len(c["ecrans"]) * .6)
        for n, e in enumerate(c["ecrans"], 1):
            deja = set()
            tete = f'<div>{sur}<h2 tabindex="-1">{E(e["titre"])}</h2><div class="txt">{self.ps(e["texte"], deja)}</div>{self.replis(e, deja)}</div>'
            if e.get("schema"):
                schema = self.schema(e["schema"], deja, self.sources(e["sources"], avertissement=False))
                corps = f'<div class="duo">{tete}{schema}</div>' + self.avis(e["sources"], e.get("droit"))
            else:
                corps = tete + self.sources(e["sources"], e.get("droit"))
            v(str(n), corps)
            if n == coupe:
                question = E(k.get("question_suite", k["question"]))
                activite = f'<p class="activite">{E(k["activite"])}</p>' if k.get("activite") else ""
                v("cas-2", f'<p class="sur">Chapitre {i} · Situation fictive, la suite</p><h2 tabindex="-1">{question}</h2><div class="txt">{self.ps(k["suite"], set())}</div><div class="filet">{activite}</div>{relire}', "cas")
        carte = "carte lx-carte"
        piste = f'<p class="piste filet">{E(k["piste"])}</p>' if k.get("piste") else ""
        v("cas-3", f'<p class="sur">Chapitre {i} · Situation fictive, la conclusion</p><h2 tabindex="-1">Ce qui peut se dire de la situation</h2>{piste}'
          f'<div class="grille"><div class="{carte}"><h3>La suite possible</h3>{self.ps(k["issue"], set())}</div>'
          f'<div class="{carte}"><h3>Ce qui reste incertain</h3>{self.ps(k["incertain"], set())}</div></div>'
          + relire + self.sources(k.get("sources", []), c.get("droit")))
        p = c.get("pratique") or {"items": []}
        for n, x in enumerate(p["items"], 1):
            deja = set()
            cote = f'<div class="suites"><div class="carte lx-carte"><h3>Ce que fait cette phrase</h3><p>{self.texte(x["pourquoi"], deja)}</p></div><div class="carte bloque lx-creux"><h3>{E(x["bloque"]["si"])}</h3><p>{self.texte(x["bloque"]["alors"][0].upper() + x["bloque"]["alors"][1:], deja)}</p></div></div>'
            v("pratique" if n == 1 else f"pratique-{n}", f'<p class="sur">{E(p["titre"])},\u00a0{n}\u00a0sur\u00a0{len(p["items"])}</p><div class="duo"><div><h2 class="moment" tabindex="-1">{E(x["moment"])}</h2><p class="paroles lx-carte lx-carte--grande">{E(x["dire"])}</p></div>{cote}</div>' + self.sources(p["sources"], c.get("droit")))
        v("retenir", f'<div class="duo"><div>{sur}<h2 tabindex="-1">À retenir</h2><ol class="msg lx-carte lx-carte--grande">' + "".join(f'<li><span class="num lx-medaillon">{j}</span><span>{E(x)}</span></li>' for j, x in enumerate(c["messages"], 1)) + f'</ol></div>{self.piece(c["piece"])}</div>{self.sources([], c.get("droit"))}')
        q = lambda j: f"{ident}-q{j}"
        v("quiz", f'{sur}<h2 tabindex="-1">Quiz</h2><div class="grille">' + "".join(f'<fieldset class="carte lx-carte choix"><legend>{E(x["question"])}</legend>' + "".join(f'<div class="rep"><input type="radio" id="{q(j)}-{b}" name="{q(j)}" value="{b}"><label class="lx-choix" for="{q(j)}-{b}"><span class="lx-clou"></span><span>{E(y)}</span></label></div>' for b, y in enumerate(x["choix"])) + "</fieldset>" for j, x in enumerate(c["quiz"])) + "</div>")
        v("quiz-reponses", f'{sur}<h2 tabindex="-1">Quiz\u00a0: les réponses expliquées</h2><ol class="grille vf">' + "".join(f'<li class="carte lx-carte vrai"><h3>{E(x["question"])}</h3><p class="etiq lx-creux">{OUI}{E(x["choix"][x["bonne"]])}</p><p>{E(x["explication"])}</p><p id="{q(j)}-r" data-b="{x["bonne"]}"></p>{self.sources(x["sources"], avertissement=False)}</li>' for j, x in enumerate(c["quiz"])) + "</ol>" + self.avis([s for x in c["quiz"] for s in x["sources"]], c.get("droit")))

        chapitres = self.d["chapitres"]
        suivant = ("#" + chapitres[i]["id"], "Chapitre suivant") if i < len(chapitres) else ("#bilan", "Bilan du cours")
        reprise = f'<div class="filet"><h3>À refaire de mémoire</h3><p>{E(c["reprise"])}</p><a href="#{E(ident)}-quiz">Reprendre le quiz</a></div>' if c.get("reprise") else ""
        v("cloture", f'{sur}<h2 tabindex="-1">La suite du cours</h2>{reprise}<ol class="chaps">{plan}</ol>'
          f'<p class="cours-suite"><a class="lx-touche lx-touche--petite" href="{E(suivant[0])}">{E(suivant[1])}</a><a href="#sources{f"-{i}" if i > 1 else ""}">Sources du chapitre</a></p>')

    @staticmethod
    def cites(o):
        """Les sources citées dans un chapitre, dans l'ordre où elles arrivent."""
        if isinstance(o, list):
            return [i for v in o for i in Cours.cites(v)]
        return [i for k, v in o.items() for i in (v if k == "sources" else Cours.cites(v))] if isinstance(o, dict) else []

    def notions(self, c):
        """Les écrans d'un chapitre, dans le plan."""
        ici = [("vf", "Vrai ou faux"), ("cas", c["cas"].get("titre", "La situation"))] + [(str(n), e["titre"]) for n, e in enumerate(c["ecrans"], 1)] + ([("pratique", c["pratique"]["titre"])] if c.get("pratique") else []) + [("retenir", "À retenir"), ("quiz", "Quiz"), ("cloture", "La suite du cours")]
        return f'<details data-chapitre="{E(c["id"])}"><summary>Le détail du chapitre<span class="cache"> {E(c["titre"])}</span></summary><ul>' + "".join(f'<li><a href="#{E(c["id"])}-{s}">{E(x)}</a></li>' for s, x in ici) + "</ul></details>"

    def bibliographie(self):
        """Un écran de sources par chapitre. Une source est écrite une fois, au premier chapitre qui la cite."""
        ou = {}
        for i, c in enumerate(self.d["chapitres"], 1):
            for s in dict.fromkeys(self.cites(c)):
                ou.setdefault(s, []).append(i)
        nom = lambda j: "sources" if j == 1 else f"sources-{j}"
        total = len(self.d["chapitres"])
        for i, c in enumerate(self.d["chapitres"], 1):
            refs = sorted(((s, self.d["sources"][s], n[1:]) for s, n in ou.items() if n[0] == i), key=lambda x: x[1]["apa"].lower())
            aussi = lambda n: "" if not n else f' Aussi citée au{"x chapitres" if len(n) > 1 else " chapitre"} {" et ".join([", ".join(map(str, n[:-1])), str(n[-1])] if len(n) > 1 else [str(n[0])])}.'
            liens = "".join(f'<a class="lx-touche lx-touche--petite" href="#{nom(j)}"{" aria-current=page" if j == i else ""}>Chapitre {j}</a>' for j in range(1, total + 1))
            liens = f'<nav class="chapsrc" aria-label="Sources par chapitre">{liens}</nav>' if total > 1 else ""
            fin = f'<p class="src">{E(self.d["mentions"])}</p>' if i == total else ""
            self.vue(nom(i), "sources", "Sources", f'<p class="sur">{E(c["titre"])}</p><h2 tabindex="-1">Sources du chapitre {i}</h2>{champ("sources", "Chercher une source")}{liens}<ol class="liste refs">' + "".join(f'<li id="source-{E(k)}" data-court="{E(self.court(k))}">{E(x["apa"])} <a href="{E(x["url"])}" target="_blank" rel="noopener">Ouvrir la source</a>{aussi(n)}</li>' for k, x, n in refs) + f"</ol>{fin}")

    def page(self):
        d = self.d
        chaps = d["chapitres"]
        cartes = "".join(f'<a class="ec-carte lx-carte lx-carte--touche" data-ec-cible href="#{E(c["id"])}"><span class="ec-image">{self.image(c["piece"], "")}</span><span class="ec-texte"><b class="lx-medaillon">{i}</b><span>{E(c["titre"])}</span></span></a>' for i, c in enumerate(chaps, 1))
        outils = "".join(f'<a class="lx-touche lx-touche--petite" href="#{a}">{t}' + (f'<span class="virgule">, </span><span class="nombre">{n}</span>' if n else "") + "</a>" for a, t, n in (("mots", "Glossaire", f'{len(d["glossaire"])}\u00a0mots'), ("sources", "Sources", f'{len(d["sources"])}\u00a0références'), ("bilan", "Bilan du cours", "")))
        self.vue("accueil", "accueil", d["titre"], f'<div class="ec-premier" data-ec-repli="3"><div class="tete"><div><h1 tabindex="-1">{self.titre(d["titre"])}</h1><p class="sous ec-facultatif">{E(d["sous_titre"])}</p></div><div class="entrer">{champ("tout", 'Chercher<span class="long"> dans le cours</span>')}<a class="lx-touche lx-touche--pleine debut" href="#{E(chaps[0]["id"])}">Commencer</a></div></div><div class="ec-choix"><nav class="ec-grille" aria-label="Chapitres" data-n="{len(chaps)}">{cartes}</nav><p class="outils">{outils}</p></div></div><p class="src">{E(d["public"])}<br>Dr FENOHASINA T.J. Felicien, psychiatre.</p>', "couv")
        for i, c in enumerate(d["chapitres"], 1):
            self.chapitre(i, c)
        self.vue("bilan", "bilan", "Le bilan du cours", '<h2 tabindex="-1">Le bilan du cours</h2><ol class="grille bilan">' + "".join(f'<li class="carte lx-carte"><h3><a href="#{E(c["id"])}">{i}. {E(c["titre"])}</a></h3><ul class="puces">' + "".join(f"<li>{E(x)}</li>" for x in c["messages"]) + "</ul></li>" for i, c in enumerate(d["chapitres"], 1)) + "</ol>")
        noms = sorted(d["glossaire"].items(), key=lambda x: ancre(x[0]))
        self.vue("mots", "mots", "Glossaire", f'<h2 tabindex="-1">Glossaire</h2>{champ("mots", "Chercher un mot")}<dl class="liste gloss">' + "".join(f'<div id="mot-{ancre(m)}"><dt>{E(m)}</dt><dd>{E(s)}</dd></div>' for m, s in noms) + "</dl>")
        self.bibliographie()
        detail = "".join(f'<li><a href="#{E(c["id"])}"><b class="lx-medaillon">{i}</b>{E(c["titre"])}</a>{self.notions(c)}</li>' for i, c in enumerate(d["chapitres"], 1))
        plan = f'<li><a href="#accueil"><b></b>Accueil</a></li>{detail}<li><a href="#bilan"><b></b>Le bilan du cours</a></li><li><a href="#mots"><b></b>Glossaire</a></li><li><a href="#sources"><b></b>Sources</a></li>'
        filtres = "".join(f'<button type="button" class="lx-touche lx-touche--petite" data-filtre="{k}" aria-pressed="{"true" if k == "tout" else "false"}">{t}</button>' for k, t in (("tout", "Tout"), ("cours", "Cours"), ("mots", "Glossaire"), ("sources", "Sources")))
        tete_plan = tete("<h2>Plan du cours</h2>", "dit-plan", "Choisissez le chapitre ou le passage que vous voulez lire.")
        tete_cherche = tete('<label id="cherche-nom" for="cherche-q">Chercher</label>', "dit-cherche", "Saisissez quelques mots, puis choisissez un résultat pour l’ouvrir.")
        corps = f'''<body class="luxe"><a class="saut lx-touche lx-touche--petite" href="#accueil">Aller au cours</a>
<header class="barre barre-fixe lx-bande lx-bande--haut"><a class="lx-touche lx-touche--sombre barre-accueil" href="#accueil"><span>Accueil</span></a><a class="lx-touche lx-touche--sombre barre-retour" href="#accueil"><span>Retour</span></a><button type="button" class="ici" aria-haspopup="dialog">{fleche("M4 7h16M4 12h16M4 17h10")}<span>Plan</span><span class="lieu" aria-hidden="true"></span></button><span class="rang"></span><nav aria-label="Rubriques"><a href="#mots">Glossaire</a><a href="#sources">Sources</a></nav><button type="button" class="lx-touche lx-touche--petite loupe" data-cherche="tout" aria-haspopup="dialog">{LOUPE}<span>Chercher</span></button><i class="fil" aria-hidden="true"></i></header>
<dialog class="plan lx-carte" aria-label="Plan du cours">{tete_plan}<p class="plan-lieu">Vous lisez <strong class="lieu"></strong></p><ol>{plan}<li><label class="projection"><input type="checkbox" autocomplete="off"><span><strong>Mode projection</strong><br>Passer directement d’une diapo à l’autre.</span></label></li></ol></dialog>
<dialog class="cherche lx-carte" aria-labelledby="cherche-nom"><div class="quoi">{tete_cherche}<input type="search" id="cherche-q" class="lx-champ" autocomplete="off" spellcheck="false" enterkeyhint="search"><div class="filtres" role="group" aria-label="Où chercher">{filtres}</div></div><p class="combien" role="status"></p><div class="trouve"></div></dialog>
<main>{"".join(self.vues)}</main>
<nav class="pas" aria-label="Pages du cours"><p class="ou"><span class="lieu" aria-hidden="true"></span><span class="rang"></span></p><button type="button" class="lx-touche re">{fleche("m15 5-7 7 7 7")}<span>Précédent</span></button><button type="button" class="lx-touche lx-touche--pleine av">{fleche("m9 5 7 7-7 7")}<span>Suivant</span></button></nav>
<dialog class="def lx-carte" aria-labelledby="def-mot" aria-describedby="def-sens"><div class="fenetre-tete"><h2 id="def-mot"></h2><button type="button" class="lx-touche lx-touche--petite fenetre-fermer" autofocus>Fermer</button></div><p id="def-sens"></p></dialog>
<script>(() => {{
{(ICI / "lecture.js").read_text("utf-8")}
{(ICI / "page.js").read_text("utf-8")}
}})();</script>{module("barre.js")}{module("naviguer.js")}{module("ecran.js", 'addEventListener("cours:accueil", regleLEcran);')}</body></html>
'''
        css = polices(corps) + "".join((SOCLE / n).read_text("utf-8") for n in ("jetons.css", "luxe.css", "luxe-nuit.css", "barre.css", "naviguer.css", "ecran.css")) + (ICI / "style.css").read_text("utf-8")
        return f'''<!DOCTYPE html>
<html lang="fr" data-titre="{E(d["titre"])}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,interactive-widget=resizes-content">
<title>{E(d["titre"])}</title><meta name="description" content="{E(d["sous_titre"])}">
<style>{css}</style></head>
{corps}'''


if __name__ == "__main__":
    socle_intact()
    donnees = insecables(json.loads((RACINE / "cours.json").read_text("utf-8")))
    alts = json.loads((RACINE / "images" / "textes.json").read_text("utf-8"))
    sortie = RACINE / "index.html"
    sortie.write_text(Cours(donnees, alts).page(), "utf-8")
    print(f"{sortie} : {sortie.stat().st_size // 1024} Ko")
