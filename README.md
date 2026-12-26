# TM_88

[Français](#français) | [English](#english)

---

## Français

Bibliothèque Python et outil en ligne de commande pour imprimer du texte, des images et des « fiches » sur une imprimante à tickets **Epson TM-T88III** reliée en série (RS-232), sous Linux.

Ce n'est pas un pilote CUPS : le script envoie lui-même les commandes ESC/POS sur le port série, et l'imprimante n'apparaît donc pas dans le menu « Imprimer » des applications.

### Prérequis

- Linux et Python 3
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
# Donne à l'utilisateur l'accès aux ports série
sudo usermod -aG dialout $USER
# Puis se déconnecter et se reconnecter (ou ouvrir un shell avec : newgrp dialout)
groups   # « dialout » doit apparaître dans la liste

# Environnement virtuel et dépendances
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Utilisation en ligne de commande

```bash
python3 tm88.py --etat                  # l'imprimante répond-elle ?
python3 tm88.py --test                  # imprime une fiche de démonstration
python3 tm88.py --image dessin.png      # imprime une image seule
python3 tm88.py --fiche fiche.json      # imprime une fiche complète
```

| Option   | Valeur par défaut | Rôle                                        |
|----------|-------------------|---------------------------------------------|
| `--port` | `/dev/ttyUSB0`    | Port série                                  |
| `--baud` | `38400`           | Vitesse, à régler comme les DIP switches de l'imprimante |
| `--flux` | `auto`            | Contrôle de flux : `auto`, `dsr`, `cts` ou `aucun` |
| `--largeur` | `512`          | Points imprimables (576 pour un modèle 80 mm à 203 dpi) |
| `--colonnes` | `42`          | Caractères par ligne en police A (48 à 203 dpi) |

### Format d'une fiche (JSON)

Tous les champs sont facultatifs :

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

### Dépannage

- **`Permission denied` sur `/dev/ttyUSB0`** : l'utilisateur n'est pas dans le groupe `dialout`, ou la session n'a pas été rouverte depuis.
- **« Pas de réponse valide »** : vérifier l'alimentation, le câble (il doit être croisé, *null-modem*) et la vitesse. Celle-ci doit correspondre aux DIP switches de l'imprimante ; essayer par exemple `--baud 9600`.
- **« ni DSR ni CTS actifs »** : capot ouvert, imprimante éteinte ou câble incomplet. `--flux aucun` force l'envoi sans contrôle de flux.
- **Accents** : le texte est envoyé en page de code CP1252 ; les caractères absents de cette page sont simplifiés (par exemple `ő` → `o`).

### Licence

MIT, voir [LICENSE](LICENSE).

---

## English

Python library and command-line tool to print text, images and "cards" on an **Epson TM-T88III** receipt printer connected over serial (RS-232), on Linux.

It is not a CUPS driver: the script sends ESC/POS commands straight to the serial port, so the printer does not show up in applications' "Print" menu.

### Requirements

- Linux and Python 3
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
# Give your user access to serial ports
sudo usermod -aG dialout $USER
# Then log out and back in (or open a shell with: newgrp dialout)
groups   # "dialout" must be listed

# Virtual environment and dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Command-line usage

```bash
python3 tm88.py --etat                  # is the printer answering? (status)
python3 tm88.py --test                  # print a demo card
python3 tm88.py --image dessin.png      # print a single image
python3 tm88.py --fiche fiche.json      # print a full card
```

| Option   | Default        | Purpose                                     |
|----------|----------------|---------------------------------------------|
| `--port` | `/dev/ttyUSB0` | Serial port                                 |
| `--baud` | `38400`        | Baud rate, must match the printer's DIP switches |
| `--flux` | `auto`         | Flow control: `auto`, `dsr`, `cts` or `aucun` (none) |
| `--largeur` | `512`       | Printable dots (576 for an 80 mm, 203 dpi model) |
| `--colonnes` | `42`       | Characters per line in font A (48 at 203 dpi) |

### Card format (JSON)

All fields are optional (keys are in French: title, illustration, note, story, table, closing):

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

### Troubleshooting

- **`Permission denied` on `/dev/ttyUSB0`**: the user is not in the `dialout` group, or hasn't logged back in since being added.
- **"Pas de réponse valide" (no valid answer)**: check power, the cable (it must be crossed, *null-modem*) and the baud rate. It must match the printer's DIP switches; try e.g. `--baud 9600`.
- **"ni DSR ni CTS actifs" (neither DSR nor CTS active)**: cover open, printer off or incomplete cable. `--flux aucun` forces sending without flow control.
- **Accents**: text is sent in the CP1252 code page; characters outside it are simplified (e.g. `ő` → `o`).

### License

MIT, see [LICENSE](LICENSE).
