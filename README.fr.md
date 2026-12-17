# Otto

[English](README.md) · [Projet](https://agent-frontier.github.io/otto/) · [Guides](docs/usage.md)

Repartir de zéro ne devrait pas faire perdre ce qui a marché. Vous fixez l'objectif.
Otto donne au modèle un terminal Bash et une conversation qu'il peut modifier pour garder le contexte utile.

## Pourquoi Otto ?

Une même commande apparaît dans deux fichiers de ventes. Le premier essai la compte deux fois.
Un contrôle du total révèle l'erreur. Nous voulons qu'un autre agent puisse tenter une approche différente
sans écraser le travail précédent. Vous choisissez le résultat à garder.

| État | Fonctions |
|---|---|
| Disponible | Terminal, navigateur, historique modifiable, suivi de la consommation et points de restauration. |
| Expérimental | [GitHub Copilot](docs/copilot.md) avec le SDK facultatif pour Python 3.11 ou plus récent. |
| Prévu | Rust, Tauri, essais isolés en parallèle et partage des leçons apprises. |

## Démarrer

Utilisez Linux, macOS ou WSL2 sous Windows avec Git et [uv](https://docs.astral.sh/uv/).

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
Lancez `uv run otto` dans le terminal ou `uv run otto web` pour le navigateur.
Les données se trouvent dans `~/.otto`. Otto n'importe aucun compte ni historique existant.

## Pour aller plus loin

[Configuration](docs/config.md) · [Sécurité](docs/security.md) · [Espace de travail](docs/workbench.md) ·
[Application de bureau](desktop/README.md) (Node 22.12+)

Otto est issu de [Microsoft FreeHand](https://github.com/microsoft/FreeHand) et maintenu indépendamment.
[Licence MIT](LICENSE) · [Mentions légales](THIRD_PARTY_NOTICES.md)
