# Otto

[English](README.md) · [Projet](https://agent-frontier.github.io/otto/)
· [Wiki](https://agent-frontier.github.io/otto/wiki/) · [Glossaire en anglais](docs/glossary.md)

Repartir de zéro ne devrait pas faire perdre ce qui a marché. Vous fixez l'objectif.
Otto donne au modèle [Bash](https://www.gnu.org/software/bash/) pour exécuter des commandes et un historique modifiable.

## Pourquoi Otto ?

Une même commande apparaît dans deux fichiers de ventes. Le premier essai la compte deux fois.
Un contrôle du total révèle l'erreur. Nous voulons qu'un autre agent puisse tenter une approche différente
sans écraser le travail précédent. Vous choisissez le résultat à garder.

| État | Fonctions |
|---|---|
| Disponible | Terminal, navigateur, historique modifiable, suivi de la consommation et points de restauration. |
| Expérimental | [GitHub Copilot](docs/copilot.md) avec la bibliothèque facultative pour Python 3.11 ou plus récent. |
| Prévu | [Application native](docs/architecture.md), essais isolés et partage des leçons apprises. |

## Démarrer

Utilisez un terminal Linux ou macOS. Sous Windows, ouvrez le terminal Linux de
[WSL2](https://learn.microsoft.com/fr-fr/windows/wsl/install).
[Git](https://git-scm.com/downloads) copie le projet et [uv](https://docs.astral.sh/uv/) configure Python.

**Otto n'isole pas les commandes.** Bash dispose de vos droits et ne demande pas de confirmation.
Utilisez un environnement jetable si vous ne connaissez pas le projet.

```sh
git clone https://github.com/agent-frontier/otto.git
cd otto
uv sync --locked --python 3.12 --extra dev
uv run --no-sync otto --version
```

La dernière commande affiche `otto` et sa version sans appeler de modèle. Le paquet PyPI `otto` est sans rapport.

Choisissez une [connexion](docs/usage.md#providers) ou consultez le [guide Copilot](docs/copilot.md).
Lancez `uv run --no-sync otto` dans le terminal ou `uv run --no-sync otto web` pour le navigateur.
Les données se trouvent dans `~/.otto`. Otto n'importe aucun compte ni historique existant.

## Pour aller plus loin

[Configuration](docs/config.md) · [Sécurité](docs/security.md) · [Espace de travail](docs/workbench.md) ·
[Application de bureau](desktop/README.md) (Node 22.12+)

Otto est issu de [Microsoft FreeHand](https://github.com/microsoft/FreeHand) et maintenu indépendamment.
[Licence MIT](LICENSE) · [Mentions légales](THIRD_PARTY_NOTICES.md)
