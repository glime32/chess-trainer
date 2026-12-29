<p align="center"><img src="docs/banner-chess-trainer.png" alt="chess-trainer" width="100%"></p>

<p align="center"><img src="https://img.shields.io/badge/platform-Linux%20·%20KDE%20Plasma-000000?style=flat-square" alt="platform"> <img src="https://img.shields.io/badge/python-3-3776ab?style=flat-square" alt="python"> <img src="https://img.shields.io/badge/license-MIT-610089?style=flat-square" alt="license"></p>

<p align="center"><a href="README.md">🇬🇧 English version</a></p>

**Une petite fenêtre toujours au premier plan qui analyse avec Stockfish la position d'échecs que tu viens de copier (FEN ou PGN) : les 3 meilleurs coups en flèches, avec leur évaluation et la suite.**

Pratique pour revoir tes parties, travailler une ouverture ou vérifier un problème sans quitter la page que tu lis.

<p align="center"><img src="docs/chess-trainer.png" width="820" alt="chess-trainer"></p>

## Utilisation

**Télécharger :** [dernière version](https://github.com/glime32/chess-trainer/releases/latest), prêt à servir.

1. Copie une FEN ou un PGN (sur lichess, chess.com, dans un PDF…).
2. Appuie sur ton raccourci : la fenêtre s'ouvre sur la position. Rappuyer la cache ou l'affiche (la fenêtre déjà lancée est réutilisée grâce à un socket local, pas de deuxième moteur).
3. Touches : **R** ou **Ctrl+V** relit le presse-papier, **F** retourne l'échiquier, **Échap** cache, **Q** quitte. Glisser la fenêtre la déplace (marche sous Wayland).

### Revoir les positions ratées

1. **A** note la position affichée, une fois l'analyse finie. Elle revient le lendemain.
2. À l'ouverture, la fenêtre dit combien de positions sont à revoir. **E** en pose une, sans flèche : clique la pièce, puis sa case.
3. Trouvé : elle revient après 3 jours, puis 7, puis elle est acquise. Raté : elle repart à 1 jour. Un coup presque aussi bon que le meilleur (0,30 pion au plus) compte comme trouvé.

Les positions restent sur ton PC, dans `~/.local/share/chess-trainer/a-revoir.json`.

L'échiquier est vu du côté qui a le trait. Réglages en haut de `trainer.py` : temps de calcul (`THINK`, 1,5 s), nombre de lignes (`LINES`), taille et couleurs de l'échiquier, jours de révision (`DAYS`). Essais, sans écran ni Stockfish : `python3 test_trainer.py`.

## Installation

```bash
sudo pacman -S --needed stockfish python-pyqt6 python-chess   # Arch / CachyOS
git clone https://github.com/glime32/chess-trainer
```

Ensuite, associe `python3 /chemin/vers/chess-trainer/trainer.py` à un raccourci (KDE : *Configuration du système → Raccourcis → Ajouter → Commande*).

> [!IMPORTANT]
> Pour l'analyse et l'entraînement seulement. Utiliser un moteur pendant une partie en cours, c'est de la triche, et les sites d'échecs bannissent les comptes pour ça.
