# Case management : relier les soins et la vie

**[Ouvrir le cours](https://thot586.github.io/relier-les-soins-et-la-vie-case-management/)**

Ce que fait un case manager, et ce que montrent les études. 2 chapitres, 35 sources, 3 messages clés par chapitre.

État : contrôle scientifique fait le 25 décembre 2026, voir `docs/controle-scientifique.md`. Les pages de droit n'ont pas encore été relues par un juriste : elles le disent.

## Les messages clés

### 1. Le case manager relie la personne et les services

- Le case manager relie soins, droits et vie quotidienne.
- La personne choisit ses objectifs, à partir de ses forces.
- Il fait le lien entre les intervenants et ne travaille pas seul.

### 2. L’intensité s’ajuste et les preuves varient

- Le suivi intensif réduit surtout l’hôpital chez les personnes souvent hospitalisées.
- Le FACT ajuste l’intensité, avec des preuves encore limitées.
- Les résultats dépendent du public et des soins existants.

## Voir le cours

En ligne : https://thot586.github.io/relier-les-soins-et-la-vie-case-management/

Ou ouvrir `index.html` dans un navigateur. La page est seule : elle n'a pas besoin d'internet.

- « Écran suivant » avance dans la diapo. En bas, « Diapo suivante » ou « Voir le corrigé » indique ce qui va s’ouvrir. « Précédent » remonte, puis retrouve la fin de la diapo précédente.
- Au clavier, utilisez Espace, Entrée, → ou Page suivante pour avancer. Maj + Espace, ← ou Page précédente permettent de revenir.
- Pour présenter le cours, cochez « Mode projection » dans le plan. Les commandes changent alors directement de diapo. Ce choix dure jusqu’au rechargement.
- « Reprendre » retrouve le passage lu sur cet appareil si le navigateur accepte le stockage local. Les réponses aux questions restent dans la page.
- Faites défiler la page avec le doigt ou la molette.
- L'accueil tient sur un écran : la recherche, les chapitres, le glossaire, les sources et le bilan.
- Depuis la barre du haut, ouvrez le plan, le glossaire, les sources ou la recherche. Au téléphone, ouvrez le plan pour accéder au glossaire et aux sources. L’accueil n’a pas de retour. La recherche lit le cours, le glossaire et les sources.
- Un mot souligné montre son explication. « Fermer » ou Échap la referme.
- L'impression donne une version sur papier.

## Modifier le cours

Tout le contenu est dans `cours.json`. Python 3 suffit.

```bash
python3 outils/controle.py cours.json     # textes, sources et forme
python3 outils/construire.py              # refait index.html
node outils/presente.js index.html   # clavier, cas, quiz et impression, demande Playwright
node outils/regarde.js index.html /tmp/vues   # essai des écrans, de l'accueil, de la barre et de la recherche, demande Playwright
```

Le fichier `outils/lecture.js` provient de `fenohasina-socle/outils/diaporama/lecture.js`. Le générateur l’intègre pour la lecture hors ligne. Après synchronisation, reconstruire et tester aussi avec `node outils/lecture.cjs chemin/vers/index.html` depuis le socle.

## Auteur et licence

Dr FENOHASINA T.J. Felicien, psychiatre. Licence CC BY-NC-SA 4.0 pour le texte : voir `LICENCE.md`.
Les situations sont fictives. Ce cours informe. Il ne remplace ni un avis médical, ni un avis juridique.
