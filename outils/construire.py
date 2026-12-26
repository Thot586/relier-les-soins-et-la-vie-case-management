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
            out += E(t[i:a]) + f'<button type="button" class="mot" data-t="{E(mot)}" data-d="{E(sens)}">{E(t[a:b])}</button>'
            i = b
        return out + E(t[i:])

    def ps(self, ts, deja):
        return "".join(f"<p>{self.texte(t, deja)}</p>" for t in ts)

    @staticmethod
    def titre(t):
        """« Sujet : précision » s'affiche sur 2 lignes. Le deux-points reste pour le lecteur d'écran."""
        sujet, _, suite = t.partition("\u00a0: ")
        return E(sujet) + (f'<span class="cache">\u00a0: </span><span class="suite">{E(suite[0].upper() + suite[1:])}</span>' if suite else "")

    def piece(self, nom, grande=False):
        f = RACINE / "images" / (f"{nom}.webp" if grande else f"{nom}-480.webp")
        # Une image qui revient n'est écrite qu'une fois : page.js la recopie, la page reste légère.
        source = f'data-copie="{f.stem}"'
        if f.stem not in self.posees:
            self.posees.add(f.stem)
            source = f'data-piece="{f.stem}" src="data:image/webp;base64,{base64.b64encode(f.read_bytes()).decode()}"'
        return f'<span class="niche lx-niche"><img class="piece" alt="{E(self.alts[nom])}" width="480" height="480" {source}></span>'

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

    def sources(self, ids, droit=False):
        """Les liens sous la page. Une page qui cite une source de droit le dit : le juriste ne l'a pas encore relue."""
        vus = list(dict.fromkeys(ids))
        droit = AVIS if self.d.get("juriste") == "à relire" and (droit or any(self.d["sources"][i].get("droit") for i in vus)) else ""
        if not vus:
            return droit
        liens = " ; ".join(f'<a href="{E(self.d["sources"][i]["url"])}" target="_blank" rel="noopener">{E(self.court(i))}</a>' for i in vus)
        return f'<p class="src">{"Source" if len(vus) == 1 else "Sources"}\u00a0: {liens}</p>{droit}'

    def vue(self, ident, partie, lieu, corps, classe=""):
        self.vues.append(f'<section class="vue {classe}" id="{E(ident)}" data-partie="{E(partie)}" data-lieu="{E(lieu)}">{corps}</section>')

    def schema(self, s, deja):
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
        return f'<figure class="sch lx-carte"><figcaption>{E(s["titre"])}</figcaption>{c}</figure>'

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
        obj = "".join(f"<li>{E(x)}</li>" for x in c["objectifs"])
        v("", f'<div class="duo"><div>{sur}<h2 tabindex="-1">{E(c["titre"])}</h2><h3 style="margin-top:1.1em">Après ce chapitre, vous pourrez\u00a0:</h3><ul class="puces">{obj}</ul></div>{self.piece(c["piece"])}</div><ol class="chaps">{plan}</ol>', "ouv")
        v("vf", f'{sur}<h2 tabindex="-1">Vrai ou faux\u00a0?</h2><ol class="grille vf seul">' + "".join(f'<li class="carte lx-carte"><p>{E(x["affirmation"])}</p></li>' for x in c["vrai_faux"]) + "</ol>")
        deja = set()
        v("vf-reponses", f'{sur}<h2 tabindex="-1">Vrai ou faux\u00a0: les réponses</h2><ol class="grille vf">' + "".join(f'<li class="carte lx-carte {"vrai" if x["reponse"] else "faux"}"><p class="etiq lx-creux{"" if x["reponse"] else " lx-creux--garde"}">{OUI + "Vrai" if x["reponse"] else NON + "Faux"}</p><h3>{E(x["affirmation"])}</h3><p>{self.texte(x["explication"], deja)}</p></li>' for x in c["vrai_faux"]) + "</ol>" + self.sources([s for x in c["vrai_faux"] for s in x["sources"]], c.get("droit")))
        k = c["cas"]
        dialogue = self.piece(k.get("piece") or self.d.get("piece_cas", "entretien"))
        v("cas", f'<div class="duo"><div><p class="sur">Une situation fictive</p><h2 tabindex="-1">La situation</h2><div class="txt">{self.ps(k["situation"], set())}</div><p class="filet lx-creux">{E(k["question"])}</p></div>{dialogue}</div>', "cas")
        coupe = math.ceil(len(c["ecrans"]) * .6)
        for n, e in enumerate(c["ecrans"], 1):
            deja = set()
            tete = f'<div>{sur}<h2 tabindex="-1">{E(e["titre"])}</h2><div class="txt">{self.ps(e["texte"], deja)}</div>'
            s = self.schema(e["schema"], deja) if e.get("schema") else self.piece(c["piece"])
            v(str(n), f'<div class="duo">{tete}{self.replis(e, deja)}</div>{s}</div>{self.sources(e["sources"], e.get("droit"))}')
            if n == coupe:
                v("cas-2", f'<div class="duo"><div><p class="sur">Une situation fictive, la suite</p><h2 tabindex="-1">Du nouveau dans la situation</h2><div class="txt">{self.ps(k["suite"], set())}</div><p class="filet lx-creux">{E(k["question"])}</p></div>{dialogue}</div>', "cas")
        v("cas-3", f'<p class="sur">Une situation fictive, la fin</p><h2 tabindex="-1">Ce qui peut se dire de la situation</h2><div class="grille"><div class="carte lx-carte"><h3>Ce qui peut se dire</h3>{self.ps(k["issue"], set())}</div><div class="carte lx-carte"><h3>Ce qui reste incertain</h3>{self.ps(k["incertain"], set())}</div></div>{self.sources([], c.get("droit"))}')
        p = c["pratique"]
        for n, x in enumerate(p["items"], 1):
            deja = set()
            cote = f'<div class="suites"><div class="carte lx-carte"><h3>Ce que fait cette phrase</h3><p>{self.texte(x["pourquoi"], deja)}</p></div><div class="carte bloque lx-creux"><h3>{E(x["bloque"]["si"])}</h3><p>{self.texte(x["bloque"]["alors"][0].upper() + x["bloque"]["alors"][1:], deja)}</p></div></div>'
            v("pratique" if n == 1 else f"pratique-{n}", f'<p class="sur">{E(p["titre"])},\u00a0{n}\u00a0sur\u00a0{len(p["items"])}</p><div class="duo"><div><h2 class="moment" tabindex="-1">{E(x["moment"])}</h2><p class="paroles lx-carte lx-carte--grande">{E(x["dire"])}</p></div>{cote}</div>' + self.sources(p["sources"], c.get("droit")))
        v("retenir", f'<div class="duo"><div>{sur}<h2 tabindex="-1">À retenir</h2><ol class="msg lx-carte lx-carte--grande">' + "".join(f'<li><span class="num lx-medaillon">{j}</span><span>{E(x)}</span></li>' for j, x in enumerate(c["messages"], 1)) + f'</ol></div>{self.piece(c["piece"])}</div>{self.sources([], c.get("droit"))}')
        q = lambda j: f"{ident}-q{j}"
        v("quiz", f'{sur}<h2 tabindex="-1">Quiz</h2><div class="grille">' + "".join(f'<fieldset class="carte lx-carte choix"><legend>{E(x["question"])}</legend>' + "".join(f'<div class="rep"><input type="radio" id="{q(j)}-{b}" name="{q(j)}" value="{b}"><label class="lx-choix" for="{q(j)}-{b}"><span class="lx-clou"></span><span>{E(y)}</span></label></div>' for b, y in enumerate(x["choix"])) + "</fieldset>" for j, x in enumerate(c["quiz"])) + "</div>")
        v("quiz-reponses", f'{sur}<h2 tabindex="-1">Quiz\u00a0: les réponses expliquées</h2><ol class="grille vf">' + "".join(f'<li class="carte lx-carte vrai"><h3>{E(x["question"])}</h3><p class="etiq lx-creux">{OUI}{E(x["choix"][x["bonne"]])}</p><p>{E(x["explication"])}</p><p id="{q(j)}-r" data-b="{x["bonne"]}"></p></li>' for j, x in enumerate(c["quiz"])) + "</ol>" + self.sources([s for x in c["quiz"] for s in x["sources"]], c.get("droit")))

    @staticmethod
    def cites(o):
        """Les sources citées dans un chapitre, dans l'ordre où elles arrivent."""
        if isinstance(o, list):
            return [i for v in o for i in Cours.cites(v)]
        return [i for k, v in o.items() for i in (v if k == "sources" else Cours.cites(v))] if isinstance(o, dict) else []

    def notions(self, c):
        """Les écrans d'un chapitre, dans le plan."""
        ici = [("vf", "Vrai ou faux"), ("cas", "La situation")] + [(str(n), e["titre"]) for n, e in enumerate(c["ecrans"], 1)] + [("pratique", c["pratique"]["titre"]), ("retenir", "À retenir"), ("quiz", "Quiz")]
        return f'<details data-chapitre="{E(c["id"])}"><summary>Le détail du chapitre<span class="cache"> {E(c["titre"])}</span></summary><ul>' + "".join(f'<li><a href="#{E(c["id"])}-{s}">{E(x)}</a></li>' for s, x in ici) + "</ul></details>"

    def bibliographie(self):
        """Un écran de sources par chapitre. Une source est écrite une fois, au premier chapitre qui la cite."""
        ou = {}
        for i, c in enumerate(self.d["chapitres"], 1):
            for s in dict.fromkeys(self.cites(c)):
                ou.setdefault(s, []).append(i)
        for i, c in enumerate(self.d["chapitres"], 1):
            refs = sorted((self.d["sources"][s] | {"aussi": n[1:]} for s, n in ou.items() if n[0] == i), key=lambda s: s["apa"].lower())
            aussi = lambda n: "" if not n else f' Aussi citée au{"x chapitres" if len(n) > 1 else " chapitre"} {" et ".join([", ".join(map(str, n[:-1])), str(n[-1])] if len(n) > 1 else [str(n[0])])}.'
            fin = f'<p class="src">{E(self.d["mentions"])}</p>' if i == len(self.d["chapitres"]) else ""
            self.vue("sources" if i == 1 else f"sources-{i}", "sources", "Les sources", f'<p class="sur">Les sources du cours</p><h2 tabindex="-1">Les sources du chapitre {i}</h2><p class="sous">{E(c["titre"])}</p><ol class="liste refs">' + "".join(f'<li>{E(s["apa"])} <a href="{E(s["url"])}" target="_blank" rel="noopener">Ouvrir la source</a>{aussi(s["aussi"])}</li>' for s in refs) + f"</ol>{fin}")

    def page(self):
        d = self.d
        chaps = "".join(f'<li><a class="lx-carte lx-carte--touche" href="#{E(c["id"])}"><b class="lx-medaillon">{i}</b>{E(c["titre"])}</a></li>' for i, c in enumerate(d["chapitres"], 1))
        self.vue("accueil", "accueil", d["titre"], f'<div class="duo"><div><h1 tabindex="-1">{self.titre(d["titre"])}</h1><p class="sous">{E(d["sous_titre"])}</p><ol class="chaps">{chaps}</ol></div>{self.piece(d["piece"], True)}</div><p class="src">{E(d["public"])}<br>Dr FENOHASINA T.J. Felicien, psychiatre.</p>', "couv")
        for i, c in enumerate(d["chapitres"], 1):
            self.chapitre(i, c)
        self.vue("bilan", "bilan", "Le bilan du cours", '<h2 tabindex="-1">Le bilan du cours</h2><ol class="grille bilan">' + "".join(f'<li class="carte lx-carte"><h3><a href="#{E(c["id"])}">{i}. {E(c["titre"])}</a></h3><ul class="puces">' + "".join(f"<li>{E(x)}</li>" for x in c["messages"]) + "</ul></li>" for i, c in enumerate(d["chapitres"], 1)) + "</ol>")
        self.vue("mots", "mots", "Les mots difficiles", '<h2 tabindex="-1">Les mots difficiles</h2><dl class="liste">' + "".join(f"<div><dt>{E(m)}</dt><dd>{E(s)}</dd></div>" for m, s in sorted(d["glossaire"].items(), key=lambda x: x[0].lower())) + "</dl>")
        self.bibliographie()
        detail = "".join(f'<li><a href="#{E(c["id"])}"><b class="lx-medaillon">{i}</b>{E(c["titre"])}</a>{self.notions(c)}</li>' for i, c in enumerate(d["chapitres"], 1))
        plan = f'<li><a href="#accueil"><b></b>Début du cours</a></li>{detail}<li><a href="#bilan"><b></b>Le bilan du cours</a></li><li><a href="#mots"><b></b>Les mots difficiles</a></li><li><a href="#sources"><b></b>Les sources</a></li>'
        corps = f'''<body class="luxe"><a class="saut lx-touche lx-touche--petite" href="#accueil">Aller au cours</a>
<header class="barre"><button type="button" class="ici lx-touche lx-touche--petite" aria-haspopup="dialog">{fleche("M4 7h16M4 12h16M4 17h10")}<span></span></button><span class="rang"></span><i class="fil"></i></header>
<dialog class="plan lx-carte" aria-label="Plan du cours"><header><h2>Plan du cours</h2><button type="button" class="lx-touche lx-touche--petite ferme">Fermer</button></header><ol>{plan}</ol></dialog>
<main>{"".join(self.vues)}</main>
<nav class="pas" aria-label="Avancer dans le cours"><button type="button" class="lx-touche re" aria-label="Précédent">{fleche("m15 5-7 7 7 7")}</button><button type="button" class="lx-touche lx-touche--pleine av" aria-label="Suivant">{fleche("m9 5 7 7-7 7")}</button></nav>
<div class="def lx-carte" popover role="status"></div>
<script>{(ICI / "page.js").read_text("utf-8")}</script></body></html>
'''
        css = polices(corps) + "".join((SOCLE / n).read_text("utf-8") for n in ("jetons.css", "luxe.css", "luxe-nuit.css")) + (ICI / "style.css").read_text("utf-8")
        return f'''<!DOCTYPE html>
<html lang="fr" data-titre="{E(d["titre"])}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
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
