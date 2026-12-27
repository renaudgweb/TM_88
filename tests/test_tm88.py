"""Tests sans matériel : le port série est remplacé par SerieFactice."""
import json
import os
import sys

import pytest
import serial
from PIL import Image

import tm88
from tm88 import ErreurImprimante, Imprimante

INIT = b"\x1b@\x1bt\x10"
FIN_TEXTE = b"\x1d!\x00\x1bE\x00\x1ba\x00"
COUPE = b"\x1dVB\x00"


class SerieFactice:
    """Enregistre les octets écrits et répond à DLE EOT."""

    dsr = True
    cts = False
    reponses = {2: b"\x12", 4: b"\x12"}

    def __init__(self, port=None, baud=None, **options):
        self.port, self.baud, self.options = port, baud, options
        self.recu = bytearray()
        self.blocs = []
        self.ferme = False
        self._entree = b""

    def write(self, donnees):
        self.recu += donnees
        self.blocs.append(len(donnees))
        if donnees[:2] == b"\x10\x04":
            self._entree = self.reponses.get(donnees[2], b"")

    def read(self, n):
        lu, self._entree = self._entree[:n], self._entree[n:]
        return lu

    def flush(self):
        pass

    def reset_input_buffer(self):
        self._entree = b""

    def close(self):
        self.ferme = True


@pytest.fixture
def serie(monkeypatch):
    """Classe de port factice, à ajuster par test (dsr, cts, reponses)."""
    classe = type("Serie", (SerieFactice,), {"ouverts": []})

    def ouvrir(*args, **kwargs):
        classe.ouverts.append(classe(*args, **kwargs))
        return classe.ouverts[-1]

    monkeypatch.setattr(tm88.serial, "Serial", ouvrir)
    monkeypatch.setattr(tm88.time, "sleep", lambda _: None)
    return classe


@pytest.fixture
def imprimante(serie):
    p = Imprimante("/dev/factice")
    p.serie.recu.clear()
    p.serie.blocs.clear()
    return p


# --- connexion et contrôle de flux ----------------------------------------
def test_ouverture_et_fermeture(serie):
    with Imprimante("/dev/factice", 9600) as p:
        port = p.serie
        assert (port.port, port.baud) == ("/dev/factice", 9600)
        assert port.options == {"bytesize": 8, "parity": "N", "stopbits": 1,
                                "timeout": 1}
        assert port.recu == INIT
        assert not port.ferme
    assert port.ferme


@pytest.mark.parametrize("dsr, cts, attendu", [
    (True, True, "dsr"), (False, True, "cts"), (False, False, "aucun")])
def test_detection_du_flux(serie, capsys, dsr, cts, attendu):
    serie.dsr, serie.cts = dsr, cts
    assert Imprimante().flux == attendu
    assert ("ni DSR ni CTS" in capsys.readouterr().err) == (attendu == "aucun")


def test_ligne_de_controle_absente(serie):
    """Un adaptateur sans lignes de contrôle lève OSError."""
    def erreur(_):
        raise OSError("ioctl")
    serie.dsr = serie.cts = property(erreur)
    assert Imprimante().flux == "aucun"


def test_imprimante_occupee(serie):
    serie.dsr = False
    with pytest.raises(ErreurImprimante, match="occupée"):
        Imprimante(flux="dsr", attente=0)


def test_brut_decoupe_en_blocs(imprimante):
    donnees = bytes(range(150))
    imprimante.brut(donnees)
    assert imprimante.serie.recu == donnees
    assert imprimante.serie.blocs == [64, 64, 22]


# --- état -----------------------------------------------------------------
@pytest.mark.parametrize("r2, r4, vrais", [
    (0x12, 0x12, set()),
    (0x16, 0x12, {"capot_ouvert"}),
    (0x52, 0x12, {"erreur"}),
    (0x12, 0x72, {"papier_vide"}),
    (0x12, 0x1E, {"papier_presque_vide"}),
])
def test_etat(imprimante, serie, r2, r4, vrais):
    serie.reponses = {2: bytes([r2]), 4: bytes([r4])}
    etat = imprimante.etat()
    assert set(etat) == {"capot_ouvert", "erreur", "papier_vide",
                         "papier_presque_vide"}
    assert {cle for cle, v in etat.items() if v} == vrais
    assert imprimante.serie.recu == b"\x10\x04\x02\x10\x04\x04"


@pytest.mark.parametrize("reponse", [b"", b"\xff"])
def test_etat_sans_reponse_valide(imprimante, serie, reponse):
    serie.reponses = {2: reponse}
    with pytest.raises(ErreurImprimante, match="Pas de réponse valide"):
        imprimante.etat()


# --- adaptateur débranché ---------------------------------------------------
@pytest.mark.parametrize("action", [
    lambda p: p.etat(), lambda p: p.texte("a")], ids=["etat", "texte"])
def test_debranchement(action):
    """Vrai port pyserial, sur un pseudo-terminal que l'on ferme."""
    pty = pytest.importorskip("pty")
    maitre, esclave = pty.openpty()
    with Imprimante(os.ttyname(esclave), flux="aucun") as p:
        os.close(esclave)
        os.close(maitre)
        with pytest.raises(serial.SerialException):
            action(p)


def test_debranchement_pendant_l_envoi(imprimante, monkeypatch):
    termios = pytest.importorskip("termios")

    def flush():
        raise termios.error(5, "Input/output error")
    monkeypatch.setattr(imprimante.serie, "flush", flush)
    with pytest.raises(serial.SerialException, match="Liaison série perdue"):
        imprimante.brut(b"abc")


# --- texte ----------------------------------------------------------------
@pytest.mark.parametrize("texte, attendu", [
    ("é è ç œ €", b"\xe9 \xe8 \xe7 \x9c \x80"),
    ("e\u0301", b"\xe9"),                    # forme décomposée
    ("ő", b"o"),                             # hors CP1252 : simplifié
    ("漢", b"?"),
    ("a\nb", b"a\nb"),
    ("a\x1b@\x1d\x00b", b"a@b"),             # aucun octet de commande
])
def test_encoder(texte, attendu):
    assert Imprimante._encoder(texte) == attendu


def test_texte_mis_en_forme(imprimante):
    imprimante.texte("Été", align="centre", gras=True, double=True)
    assert imprimante.serie.recu == (
        b"\x1ba\x01\x1bE\x01\x1d!\x11" + b"\xc9t\xe9\n" + FIN_TEXTE)


def test_texte_coupe_aux_colonnes(imprimante):
    imprimante.texte("mot " * 30)
    lignes = bytes(imprimante.serie.recu).split(b"\x1d!\x00", 1)[1]
    lignes = lignes[:-len(FIN_TEXTE)].decode("cp1252").splitlines()
    assert len(lignes) > 1
    assert max(map(len, lignes)) <= 42


def test_tableau_aligne(serie):
    p = Imprimante(colonnes=20)
    p.serie.recu.clear()
    p.tableau({"Clé": "une valeur longue", "N": 3}, largeur_cle=5)
    assert p.serie.recu.decode("cp1252") == (
        "Clé   une valeur\n"
        "      longue\n"
        "N     3\n")


def test_avance_et_coupe(imprimante):
    imprimante.avance(3)
    imprimante.coupe()
    assert imprimante.serie.recu == b"\x1bd\x03" + COUPE


# --- image ----------------------------------------------------------------
@pytest.mark.parametrize("trame", [True, False])
def test_preparer(trame):
    nb = Imprimante.preparer(Image.new("RGB", (100, 50)), 203, trame)
    assert nb.mode == "1"
    assert nb.size == (200, 100)             # largeur ramenée à un multiple de 8


def test_preparer_transparence_sur_fond_blanc():
    im = Image.new("RGBA", (16, 8), (0, 0, 0, 0))
    im.paste((0, 0, 0, 255), (0, 0, 8, 8))
    nb = Imprimante.preparer(im, 16, trame=False)
    assert nb.tobytes() == b"\x00\xff" * 8   # noir à gauche, blanc à droite


def test_image_en_bandes(imprimante, tmp_path):
    """Un fichier de 16 x 300 points part en deux commandes GS v 0."""
    im = Image.new("L", (16, 300), 255)
    im.paste(0, (0, 0, 8, 300))
    im.save(tmp_path / "dessin.png")
    imprimante.image(tmp_path / "dessin.png", largeur=16, trame=False)
    assert imprimante.serie.recu == (
        b"\x1ba\x01"
        + b"\x1dv0\x00\x02\x00\x00\x01" + b"\xff\x00" * 256
        + b"\x1dv0\x00\x02\x00\x2c\x00" + b"\xff\x00" * 44
        + b"\x1ba\x00")


def test_image_limitee_a_la_largeur_imprimable(imprimante):
    imprimante.image(Image.new("L", (64, 8)), largeur=9999)
    assert b"\x1dv0\x00\x40\x00\x40\x00" in imprimante.serie.recu   # 512 x 64


# --- fiche ----------------------------------------------------------------
def test_fiche_complete(imprimante):
    imprimante.fiche({
        "cloture": "FIN", "tableau": {"CLE": "VALEUR"}, "recit": "RECIT",
        "note": "NOTE", "illustration": Image.new("L", (64, 8)),
        "titre": "TITRE"})
    recu = bytes(imprimante.serie.recu)
    reperes = [b"TITRE", b"\x1dv0", b"NOTE", b"RECIT", b"CLE", b"VALEUR",
               b"-" * 42, b"FIN", COUPE]
    positions = [recu.index(r) for r in reperes]
    assert positions == sorted(positions)
    assert recu.endswith(COUPE)


def test_fiche_vide(imprimante):
    imprimante.fiche({})
    assert imprimante.serie.recu == COUPE


def test_fiche_image_illisible_n_imprime_rien(imprimante, tmp_path):
    (tmp_path / "faux.png").write_text("pas une image")
    with pytest.raises(OSError):
        imprimante.fiche({"titre": "T", "illustration": tmp_path / "faux.png"})
    assert not imprimante.serie.recu


# --- ligne de commande ----------------------------------------------------
@pytest.fixture
def cli(serie, monkeypatch):
    def lancer(*args):
        monkeypatch.setattr(sys, "argv", ["tm88", *args])
        tm88.main()
        return serie.ouverts[-1]
    return lancer


def test_cli_etat(cli, capsys):
    port = cli("--etat", "--port", "/dev/x", "--baud", "9600")
    assert (port.port, port.baud) == ("/dev/x", 9600)
    sortie = capsys.readouterr().out
    assert "Contrôle de flux : dsr" in sortie
    assert sortie.count("non") == 4
    assert port.ferme


def test_cli_test(cli):
    assert cli("--test").recu.endswith(COUPE)


def test_cli_image(cli, tmp_path):
    Image.new("L", (64, 8)).save(tmp_path / "a.png")
    port = cli("--image", str(tmp_path / "a.png"), "--largeur", "576")
    assert b"\x1dv0\x00\x48\x00" in port.recu        # 576 points = 72 octets
    assert port.recu.endswith(COUPE)


def test_cli_fiche(cli, tmp_path):
    fichier = tmp_path / "fiche.json"
    fichier.write_text(json.dumps({"titre": "Été"}), encoding="utf-8")
    assert b"\xc9t\xe9" in cli("--fiche", str(fichier)).recu


@pytest.mark.parametrize("contenu", [None, "{pas du json"])
def test_cli_fiche_illisible(cli, tmp_path, contenu):
    fichier = tmp_path / "fiche.json"
    if contenu is not None:
        fichier.write_text(contenu)
    with pytest.raises(SystemExit, match="Erreur :"):
        cli("--fiche", str(fichier))


@pytest.mark.parametrize("contenu, message", [
    ([], "une fiche doit être un objet"),
    (None, "une fiche doit être un objet"),
    ({"titre": "T", "tableau": ["a"]}, "« tableau » doit être"),
    ({"titre": "T", "illustration": 3}, "« illustration » doit être"),
])
def test_cli_fiche_mal_formee(cli, serie, tmp_path, contenu, message):
    fichier = tmp_path / "fiche.json"
    fichier.write_text(json.dumps(contenu))
    with pytest.raises(SystemExit, match=message):
        cli("--fiche", str(fichier))
    assert serie.ouverts[-1].recu == INIT            # rien n'est imprimé


def test_cli_port_absent(cli, monkeypatch):
    def refuser(*_, **__):
        raise serial.SerialException("port introuvable")
    monkeypatch.setattr(tm88.serial, "Serial", refuser)
    with pytest.raises(SystemExit, match="port introuvable"):
        cli("--etat")


def test_cli_exige_une_action(cli):
    with pytest.raises(SystemExit) as e:
        cli()
    assert e.value.code == 2
