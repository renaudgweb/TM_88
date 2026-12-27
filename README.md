# TM_88

[Français](#français) | [English](#english)

---

## Français

Bibliothèque Python et outil en ligne de commande pour imprimer du texte, des images et des « fiches » sur une imprimante à tickets **Epson TM-T88III** reliée en série (RS-232), sous Linux.

Ce n'est pas un pilote CUPS : le script envoie lui-même les commandes ESC/POS sur le port série, et l'imprimante n'apparaît donc pas dans le menu « Imprimer » des applications.

### Fonctionnalités

- Texte aligné, en gras ou en double taille, avec retour à la ligne automatique et accents (CP1252)
- Images : mise à l'échelle, tramage ou seuil pour un dessin au trait
- Tableaux clé / valeur sur deux colonnes
- « Fiches » complètes (titre, illustration, note, récit, tableau, clôture) depuis un dictionnaire ou un fichier JSON
- État de l'imprimante : capot, papier, erreur
- Contrôle de flux DSR ou CTS, détecté automatiquement

### Prérequis

- Linux et Python 3.9 ou plus récent
- Une imprimante Epson TM-T88III reliée par un câble série croisé (*null-modem*) ou par un adaptateur USB-série (en général `/dev/ttyUSB0`)

### Imprimantes compatibles

La compatibilité dépend de la liaison (port série obligatoire) et des commandes ESC/POS utilisées : `ESC t 16` (CP1252), `GS v 0` (images), `GS V B` (coupe), `DLE EOT` (état). Seule la TM-T88III est la cible du script ; le reste est déduit des commandes, sans test sur ces machines.

| Imprimante | Compatibilité |
|---|---|
| **Epson TM-T88III** | Cible du script. |
| **Epson TM-T88IV, V, VI** (interface série) | Très probablement identique : 180 dpi, 512 points, mêmes commandes. |
| **Epson TM-T88II** | Probable ; `GS v 0` n'est peut-être pas géré par tous les firmwares. |
| **Epson TM-T20, T70, T82…** (203 dpi) | Oui, avec `--largeur 576 --colonnes 48`. |
| **Clones ESC/POS 80 mm** (Xprinter, Rongta, HOIN…), **Star / Bixolon en mode ESC/POS** | Souvent. À vérifier : numéro de page de code, réponse à `DLE EOT`, coupe. |
| **Imprimantes 58 mm** | À essayer avec `--largeur 384 --colonnes 32`. |
| **Modèles USB natifs, Ethernet, parallèle** | Non : Linux présente une imprimante USB native comme `/dev/usb/lp0`, pas comme un port série. Utiliser une carte d'interface série (ex. UB-S01 sur TM-T88) ou un adaptateur USB-série. |

### Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install tm88
```

Les dépendances ([pyserial](https://pypi.org/project/pyserial/) et [Pillow](https://pypi.org/project/pillow/)) sont installées automatiquement. L'utilisateur doit aussi avoir accès aux ports série :

```bash
sudo usermod -aG dialout $USER
# Puis se déconnecter et se reconnecter (ou ouvrir un shell avec : newgrp dialout)
groups   # « dialout » doit apparaître dans la liste
```

### Utilisation en ligne de commande

```bash
tm88 --etat                  # l'imprimante répond-elle ?
tm88 --test                  # imprime une fiche de démonstration
tm88 --image dessin.png      # imprime une image seule
tm88 --fiche fiche.json      # imprime une fiche complète
```

| Option   | Valeur par défaut | Rôle                                        |
|----------|-------------------|---------------------------------------------|
| `--port` | `/dev/ttyUSB0`    | Port série                                  |
| `--baud` | `38400`           | Vitesse, à régler comme les DIP switches de l'imprimante |
| `--flux` | `auto`            | Contrôle de flux : `auto`, `dsr`, `cts` ou `aucun` |
| `--largeur` | `512`          | Points imprimables (576 pour un modèle 80 mm à 203 dpi) |
| `--colonnes` | `42`          | Caractères par ligne en police A (48 à 203 dpi) |

### Format d'une fiche (JSON)

Tous les champs sont facultatifs. Le chemin d'`illustration` est relatif au dossier courant, pas à celui du fichier JSON.

```json
{
  "titre": "SIGNAL GARDEN",
  "illustration": "dessin.png",
  "note": "FIELD NOTE 14:32",
  "recit": "Où l'été s'achève, un cœur de cuivre écoute encore.",
  "tableau": {"Imprimante": "Epson TM-T88III", "Interface": "série RS-232"},
  "cloture": "DO NOT REPLY. Water the antenna."
}
```

### Utilisation depuis Python

```python
from tm88 import Imprimante

with Imprimante("/dev/ttyUSB0", 38400) as p:   # largeur=576, colonnes=48 à 203 dpi
    p.texte("Bonjour", align="centre", gras=True, double=True)
    p.image("dessin.png")             # trame=False pour un dessin au trait
    p.fiche({"titre": "SIGNAL GARDEN", "recit": "..."})   # coupe le papier à la fin
    print(p.etat())
```

### Référence de l'API

`Imprimante(port="/dev/ttyUSB0", baud=38400, flux="auto", attente=120, largeur=512, colonnes=42)`

`flux` vaut `"auto"`, `"dsr"`, `"cts"` ou `"aucun"` ; `attente` est le délai maximal, en secondes, pendant lequel l'imprimante peut rester occupée. À utiliser avec `with`, qui ferme le port série.

| Méthode | Rôle |
|---|---|
| `texte(texte, align="gauche", gras=False, double=False)` | Imprime un texte. `align` : `"gauche"`, `"centre"` ou `"droite"`. |
| `tableau(paires, largeur_cle=15)` | Imprime un dictionnaire sur deux colonnes. |
| `separateur()` | Imprime une ligne de tirets. |
| `image(image, largeur=None, trame=True)` | Imprime une image : chemin ou `PIL.Image.Image`. |
| `fiche(f)` | Imprime une fiche (dictionnaire au format ci-dessus), puis coupe le papier. |
| `avance(lignes=1)` | Fait avancer le papier. |
| `coupe()` | Avance jusqu'à la lame, puis coupe. |
| `etat()` | Renvoie un dictionnaire de booléens : `capot_ouvert`, `erreur`, `papier_vide`, `papier_presque_vide`. |
| `brut(donnees)` | Envoie des octets ESC/POS tels quels. |

`ErreurImprimante` (dérivée de `RuntimeError`) est levée si l'imprimante ne répond pas à `etat()` ou reste occupée au-delà d'`attente`. Les erreurs de port série sont des `serial.SerialException`.

### Dépannage

- **`Permission denied` sur `/dev/ttyUSB0`** : l'utilisateur n'est pas dans le groupe `dialout`, ou la session n'a pas été rouverte depuis.
- **« Pas de réponse valide »** : vérifier l'alimentation, le câble (il doit être croisé, *null-modem*) et la vitesse. Celle-ci doit correspondre aux DIP switches de l'imprimante ; essayer par exemple `--baud 9600`.
- **« ni DSR ni CTS actifs »** : capot ouvert, imprimante éteinte ou câble incomplet. `--flux aucun` force l'envoi sans contrôle de flux.
- **Accents** : le texte est envoyé en page de code CP1252 ; les caractères absents de cette page sont simplifiés (par exemple `ő` → `o`).

### Développement

```bash
git clone https://github.com/renaudgweb/TM_88.git
cd TM_88
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip          # --group demande pip 25.1 ou plus récent
pip install -e . --group dev
pytest                             # aucun matériel nécessaire
```

Voir aussi le [journal des modifications](https://github.com/renaudgweb/TM_88/blob/main/CHANGELOG.md) et la [procédure de publication](https://github.com/renaudgweb/TM_88/blob/main/RELEASING.md).

### Licence

Projet indépendant, sans lien avec Seiko Epson Corporation. Epson et TM-T88III sont des marques de leur propriétaire.

MIT, voir [LICENSE](https://github.com/renaudgweb/TM_88/blob/main/LICENSE).

---

## English

Python library and command-line tool to print text, images and "cards" on an **Epson TM-T88III** receipt printer connected over serial (RS-232), on Linux.

It is not a CUPS driver: the script sends ESC/POS commands straight to the serial port, so the printer does not show up in applications' "Print" menu.

### Features

- Text with alignment, bold and double size, automatic wrapping and accents (CP1252)
- Images: scaling, dithering, or thresholding for line art
- Two-column key / value tables
- Full "cards" (title, illustration, note, story, table, closing) from a dictionary or a JSON file
- Printer status: cover, paper, error
- DSR or CTS flow control, detected automatically

The API, the command-line options and the messages are in French.

### Requirements

- Linux and Python 3.9 or later
- An Epson TM-T88III connected with a crossed (*null-modem*) serial cable or a USB-serial adapter (usually `/dev/ttyUSB0`)

### Compatible printers

Compatibility depends on the link (a serial port is required) and on the ESC/POS commands used: `ESC t 16` (CP1252), `GS v 0` (images), `GS V B` (cut), `DLE EOT` (status). Only the TM-T88III is the script's target; the rest is inferred from the commands, not tested on those machines.

| Printer | Compatibility |
|---|---|
| **Epson TM-T88III** | The script's target. |
| **Epson TM-T88IV, V, VI** (serial interface) | Very likely identical: 180 dpi, 512 dots, same commands. |
| **Epson TM-T88II** | Likely; `GS v 0` may not be supported by every firmware. |
| **Epson TM-T20, T70, T82…** (203 dpi) | Yes, with `--largeur 576 --colonnes 48`. |
| **80 mm ESC/POS clones** (Xprinter, Rongta, HOIN…), **Star / Bixolon in ESC/POS mode** | Often. Check: code page number, `DLE EOT` answer, cutting. |
| **58 mm printers** | Try `--largeur 384 --colonnes 32`. |
| **Native USB, Ethernet, parallel models** | No: Linux exposes a native USB printer as `/dev/usb/lp0`, not as a serial port. Use a serial interface board (e.g. UB-S01 on a TM-T88) or a USB-serial adapter. |

### Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install tm88
```

The dependencies ([pyserial](https://pypi.org/project/pyserial/) and [Pillow](https://pypi.org/project/pillow/)) are installed automatically. Your user also needs access to the serial ports:

```bash
sudo usermod -aG dialout $USER
# Then log out and back in (or open a shell with: newgrp dialout)
groups   # "dialout" must be listed
```

### Command-line usage

```bash
tm88 --etat                  # is the printer answering? (status)
tm88 --test                  # print a demo card
tm88 --image dessin.png      # print a single image
tm88 --fiche fiche.json      # print a full card
```

| Option   | Default        | Purpose                                     |
|----------|----------------|---------------------------------------------|
| `--port` | `/dev/ttyUSB0` | Serial port                                 |
| `--baud` | `38400`        | Baud rate, must match the printer's DIP switches |
| `--flux` | `auto`         | Flow control: `auto`, `dsr`, `cts` or `aucun` (none) |
| `--largeur` | `512`       | Printable dots (576 for an 80 mm, 203 dpi model) |
| `--colonnes` | `42`       | Characters per line in font A (48 at 203 dpi) |

### Card format (JSON)

All fields are optional (keys are in French: title, illustration, note, story, table, closing). The `illustration` path is relative to the current directory, not to the JSON file.

```json
{
  "titre": "SIGNAL GARDEN",
  "illustration": "dessin.png",
  "note": "FIELD NOTE 14:32",
  "recit": "Où l'été s'achève, un cœur de cuivre écoute encore.",
  "tableau": {"Imprimante": "Epson TM-T88III", "Interface": "série RS-232"},
  "cloture": "DO NOT REPLY. Water the antenna."
}
```

### Python usage

```python
from tm88 import Imprimante

with Imprimante("/dev/ttyUSB0", 38400) as p:   # largeur=576, colonnes=48 at 203 dpi
    p.texte("Hello", align="centre", gras=True, double=True)
    p.image("dessin.png")             # trame=False for line art
    p.fiche({"titre": "SIGNAL GARDEN", "recit": "..."})   # cuts the paper at the end
    print(p.etat())
```

### API reference

`Imprimante(port="/dev/ttyUSB0", baud=38400, flux="auto", attente=120, largeur=512, colonnes=42)`

`flux` (flow control) is `"auto"`, `"dsr"`, `"cts"` or `"aucun"` (none); `attente` is how long, in seconds, the printer may stay busy. Use it with `with`, which closes the serial port.

| Method | Purpose |
|---|---|
| `texte(texte, align="gauche", gras=False, double=False)` | Prints text. `align`: `"gauche"` (left), `"centre"` or `"droite"` (right); `gras`: bold. |
| `tableau(paires, largeur_cle=15)` | Prints a dictionary in two columns. |
| `separateur()` | Prints a line of dashes. |
| `image(image, largeur=None, trame=True)` | Prints an image: path or `PIL.Image.Image`. `trame`: dithering. |
| `fiche(f)` | Prints a card (dictionary in the format above), then cuts the paper. |
| `avance(lignes=1)` | Feeds the paper. |
| `coupe()` | Feeds up to the blade, then cuts. |
| `etat()` | Returns a dictionary of booleans: `capot_ouvert` (cover open), `erreur` (error), `papier_vide` (paper out), `papier_presque_vide` (paper low). |
| `brut(donnees)` | Sends raw ESC/POS bytes. |

`ErreurImprimante` (a `RuntimeError`) is raised when the printer does not answer `etat()` or stays busy longer than `attente`. Serial port errors are `serial.SerialException`.

### Troubleshooting

- **`Permission denied` on `/dev/ttyUSB0`**: the user is not in the `dialout` group, or hasn't logged back in since being added.
- **"Pas de réponse valide" (no valid answer)**: check power, the cable (it must be crossed, *null-modem*) and the baud rate. It must match the printer's DIP switches; try e.g. `--baud 9600`.
- **"ni DSR ni CTS actifs" (neither DSR nor CTS active)**: cover open, printer off or incomplete cable. `--flux aucun` forces sending without flow control.
- **Accents**: text is sent in the CP1252 code page; characters outside it are simplified (e.g. `ő` → `o`).

### Development

```bash
git clone https://github.com/renaudgweb/TM_88.git
cd TM_88
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip          # --group needs pip 25.1 or later
pip install -e . --group dev
pytest                             # no hardware needed
```

See also the [changelog](https://github.com/renaudgweb/TM_88/blob/main/CHANGELOG.md) and the [release procedure](https://github.com/renaudgweb/TM_88/blob/main/RELEASING.md) (both in French).

### License

Independent project, not affiliated with Seiko Epson Corporation. Epson and TM-T88III are trademarks of their owner.

MIT, see [LICENSE](https://github.com/renaudgweb/TM_88/blob/main/LICENSE).
