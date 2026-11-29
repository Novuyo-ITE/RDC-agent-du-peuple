# CivIA — Kit de transmission graphique v1.1

Date : 19 novembre 2026. Projet non officiel. Les écrans et contenus sont illustratifs.

## Commencer ici
1. Lire 01_Charte/CivIA_Charte_graphique_v1.1.pdf.
2. Consulter le PDF des maquettes (six écrans, clair et sombre).
3. Importer les SVG individuels des dossiers Clair/Sombre dans Figma si nécessaire. Les tracés sont vectoriels ; le texte est converti en contours pour préserver la présentation. Ce kit ne contient pas de fichier Figma natif .fig ni de prototype fonctionnel. Les PNG à 2× servent de référence.
4. Utiliser les SVG de 03_Logos et les SVG d'icônes. Le PNG logo_reference_valide est la référence approuvée ; les SVG sont des vectorisations nettoyées aux couleurs de la charte. Logo inversé : à utiliser sur bleu institutionnel ou fond sombre. Les exports PNG du logo ont un fond transparent ; les icônes application carrées ont un fond clair.
5. Installer les polices variables Manrope et Inter (licences OFL jointes). Les maquettes PDF utilisent une police de prévisualisation proche ; lors de l'intégration, employer les polices cibles et contrôler les retours à la ligne.
6. Importer tokens.json dans le système de thèmes, ou adapter tokens.css pour le Web.

## En-tête / compte connecté (modification v1.1)
- Ordre à droite : sélecteur de langue, avatar du compte connecté.
- Le compte est représenté par un pictogramme rond avec un repère jaune de session active ; le libellé d'accessibilité doit préciser « Compte connecté ». Aucun nom personnel n'est affiché dans l'en-tête.
- Quand connecté, le bouton ouvre le profil (nom, préférences, confidentialité, déconnexion). Sans session, afficher le pictogramme sans repère avec « Se connecter » et ouvrir le parcours d'authentification.
- En cas d'image de profil absente, garder le pictogramme générique. 44 px minimum pour la cible tactile, espacement 8 px ; sur écran étroit réduire le titre, pas les cibles tactiles.
- Le changement de langue et de thème conserve le contexte de navigation.

## Intégration
Les SVG de maquettes sont des références importables (pas des composants natifs Figma). Les sources Python de mise en page sont fournies pour réédition technique, avec ReportLab et Noto Sans ; les scripts d'origine supposent un dossier output/pdf et l'image de référence à son chemin d'origine. Les composants de production restent à implémenter dans le framework de l'application.
Vérifier contrastes, états clavier/tactile/lecteur d'écran, redimensionnement des textes, état de connexion et comportement dans les langues cibles. Les modalités d'authentification, le traitement des données et les sources administratives sont à valider avant mise en production.
