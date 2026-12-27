# Publier une version

La publication d'une release GitHub déclenche [`publish.yml`](.github/workflows/publish.yml), qui teste, construit puis envoie le package sur PyPI par [Trusted Publishing](https://docs.pypi.org/trusted-publishers/) (OIDC). Aucun token PyPI n'est stocké.

Une version envoyée sur PyPI est définitive : elle ne peut être ni remplacée, ni renvoyée sous le même numéro.

## Configuration initiale (une seule fois)

1. **GitHub** : *Settings → Environments → New environment*, nommé `pypi`. Y activer *Required reviewers* avec son propre compte : chaque envoi attendra une approbation. Laisser *Prevent self-review* décoché, sinon on ne peut pas approuver sa propre release.
2. **PyPI** : avec un compte dont la double authentification est active, ouvrir <https://pypi.org/manage/account/publishing/> et ajouter un *pending publisher* GitHub :

   | Champ | Valeur |
   |---|---|
   | PyPI Project Name | `tm88` |
   | Owner | `renaudgweb` |
   | Repository name | `TM_88` |
   | Workflow name | `publish.yml` |
   | Environment name | `pypi` |

   Cela ne réserve pas le nom : il n'est acquis qu'au premier envoi.

## Chaque version

1. Choisir le numéro ([versionnage sémantique](https://semver.org/lang/fr/)) et le reporter dans `version` de `pyproject.toml`. C'est le seul endroit. Pour la première version, `0.1.0` y est déjà.
2. Compléter `CHANGELOG.md` et y mettre la date.
3. Fusionner dans `main` et attendre que les tests passent.
4. Facultatif, essai à blanc : *Actions → Publication PyPI → Run workflow*. Il construit et vérifie, sans publier.
5. Créer la release avec le tag `vX.Y.Z` sur `main` : *Releases → Draft a new release*, ou

   ```bash
   gh release create v0.1.0 --target main --title v0.1.0 --notes "Voir CHANGELOG.md"
   ```

   Le workflow s'arrête si le tag ne correspond pas à `pyproject.toml`.
6. Approuver le déploiement `pypi` dans l'onglet *Actions*.
7. Vérifier dans un environnement neuf :

   ```bash
   python3 -m venv /tmp/essai && /tmp/essai/bin/pip install tm88 && /tmp/essai/bin/tm88 --help
   ```

## Sans GitHub Actions (repli)

Créer un token sur <https://pypi.org/manage/account/token/>. Au premier envoi, il doit couvrir tout le compte ; le remplacer ensuite par un token limité au projet `tm88`.

```bash
pip install --upgrade pip && pip install . --group dev
rm -rf dist && python -m build
twine check --strict dist/*
twine upload dist/*        # utilisateur : __token__ ; mot de passe : le token
```

Ne jamais enregistrer le token dans le dépôt.

## Version défectueuse

Sur PyPI, *Manage → Releases → Options → Yank* : `pip` ne la choisit plus, sauf si elle est demandée par son numéro exact. Publier ensuite un correctif avec un nouveau numéro.
