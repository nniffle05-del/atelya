"""Script lu par Unreal Engine (Python intégré) : l'AGENT DE SÉANCE, qui garde Unreal ouvert pour tout un tournage (28/11/2026).

    UnrealEditor.exe AtelyaStudio.uproject -ExecCmds="py <ce fichier> <dossier de la séance>" -unattended -nosplash

Pourquoi : jusqu'ici Unreal était relancé pour chaque préparation et chaque rendu (6 à 14 fois par vue), et à chaque démarrage
il recense tout ce que le studio contient (3 à 6 minutes, mesuré le 28/11/2026 : 81 % du temps d'un tournage, 4 % de travail
utile). Ici Unreal démarre UNE fois ; cet agent attend la fin du recensement, puis exécute les demandes déposées dans le
dossier de la séance par outils/unreal/seance_unreal.py, une à la fois, à chaque « tic » de l'éditeur :

- {"genre": "script", "script": chemin, "args": […]} : un script Python d'Atelya (importer_maquette.py, preparer_cinematique.py),
  avec ses arguments dans sys.argv, exactement comme avec -run=pythonscript ; ses lignes unreal.log sont rendues dans la réponse ;
- {"genre": "rendre", "nom": niveau, "reglage": "Essai" | "Rendu"} : le rendu Movie Render Queue de /Game/Logements/<nom>/Plan
  avec le réglage /Game/Logements/<nom>/<reglage> (les MÊMES réglages qu'en ligne de commande), dans l'éditeur ;
- {"genre": "quitter"} : ferme Unreal.

Fichiers : commande-<n>.json (déposé par le pilote) → reponse-<n>.json ({"ok", "lignes", "erreur", "duree_s"}) ; pret.json quand
le recensement est fini. Tout s'écrit d'abord sous un nom provisoire puis se renomme (jamais de fichier lu à moitié).
"""
import json
import os
import sys
import time
import traceback
from pathlib import Path

import unreal

DOSSIER = Path([a for a in sys.argv[1:] if not a.startswith("-")][0])
REPERTOIRE = "/Game/Logements"
PAS_S = 0.2  # le dossier est regardé cinq fois par seconde

ETAT = {"debut": time.time(), "pret": False, "dernier": 0.0, "rendu": None, "executeur": None, "file": None, "poignee": None}


def _ecrire(nom, contenu):
    provisoire = DOSSIER / (nom + ".tmp")
    provisoire.write_text(json.dumps(contenu, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(provisoire, DOSSIER / nom)


def _repondre(numero, ok, lignes=(), erreur="", debut=None):
    _ecrire(f"reponse-{numero}.json", {"ok": bool(ok), "lignes": list(lignes), "erreur": erreur,
                                       "duree_s": round(time.time() - (debut or time.time()), 2)})


def _script(numero, commande):
    """Un script d'Atelya, comme en ligne de commande : sys.argv, puis le fichier exécuté ; ses unreal.log sont gardés."""
    debut = time.time()
    lignes = []
    anciens = {n: getattr(unreal, n) for n in ("log", "log_warning", "log_error")}

    def garder(nom):
        def f(message):
            lignes.append(("" if nom == "log" else "LogPython: Error: " if nom == "log_error" else "Warning: ") + str(message))
            anciens[nom](message)
        return f

    ancien_argv = sys.argv
    try:
        for n in anciens:
            setattr(unreal, n, garder(n))
        chemin = commande["script"]
        sys.argv = [chemin] + [str(a) for a in commande.get("args", [])]
        exec(compile(Path(chemin).read_text(encoding="utf-8"), chemin, "exec"), {"__name__": "__main__", "__file__": chemin})
        _repondre(numero, True, lignes, debut=debut)
    except BaseException:  # (un script qui appelle sys.exit ne doit pas fermer la séance)
        _repondre(numero, False, lignes, traceback.format_exc(), debut)
    finally:
        sys.argv = ancien_argv
        for n, f in anciens.items():
            setattr(unreal, n, f)


def _rendu_fini(executeur, reussi):
    r = ETAT["rendu"]
    ETAT["rendu"], ETAT["executeur"], ETAT["file"] = None, None, None
    if r is not None:
        _repondre(r["numero"], reussi, erreur="" if reussi else "le rendu Movie Render Queue a échoué (voir le journal d'Unreal)",
                  debut=r["debut"])


def _rendre(numero, commande):
    """Le rendu du plan avec le réglage « Essai » ou « Rendu » du niveau, par Movie Render Queue, dans l'éditeur : la réponse
    est écrite quand le rendu est fini (_rendu_fini)."""
    racine = f"{REPERTOIRE}/{commande['nom']}"
    reglage = unreal.load_asset(f"{racine}/{commande['reglage']}")
    if reglage is None:
        raise RuntimeError(f"réglage de rendu introuvable : {racine}/{commande['reglage']}")
    sous_systeme = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
    file_ = sous_systeme.get_queue()
    file_.delete_all_jobs()
    travail = file_.allocate_new_job(unreal.MoviePipelineExecutorJob)
    travail.job_name = f"{commande['nom']}-{commande['reglage']}"
    travail.map = unreal.SoftObjectPath(f"{racine}/Carte")
    travail.sequence = unreal.SoftObjectPath(f"{racine}/Plan")
    travail.set_configuration(reglage)
    executeur = unreal.MoviePipelinePIEExecutor(sous_systeme)
    executeur.on_executor_finished_delegate.add_callable_unique(_rendu_fini)
    ETAT["rendu"], ETAT["executeur"], ETAT["file"] = {"numero": numero, "debut": time.time()}, executeur, file_
    sous_systeme.render_queue_with_executor_instance(executeur)


def _numero(chemin):
    return int(chemin.stem.split("-", 1)[1])


def _tic(_duree):
    maintenant = time.time()
    if maintenant - ETAT["dernier"] < PAS_S:
        return
    ETAT["dernier"] = maintenant
    try:
        if not ETAT["pret"]:
            if unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets():
                return
            try:  # l'éditeur ne redessine pas sa vue du niveau pendant qu'il attend (la carte graphique reste au film)
                unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_set_viewport_realtime(False)
            except Exception:
                pass
            # LA GÉOMÉTRIE FINE (« Nanite ») EST COUPÉE DÈS L'OUVERTURE (29/11/2026), parce que le film a toujours été tourné
            # ainsi sans qu'on le sache : relancé pour chaque rendu (« -game »), Unreal renonce à Nanite pour les objets de 65
            # matières du logement (murs, plafonds, rideaux, literie, fer forgé… : 197 avertissements « missing usage flag
            # Nanite » par rendu, jamais lus) et affiche leur version simplifiée ; l'éditeur ouvert, lui, donne le drapeau aux
            # matières et affiche tout en fin : même vue, mêmes réglages, image 3 niveaux sur 200 plus sombre et bords fins
            # différents (écart moyen 3,6 sur 255). Coupée, la séance rend la MÊME image que l'ancienne manière (écart 0,58, au
            # pire 8 ; deux tournages à l'ancienne entre eux : 0,55 et 7). Passer un jour à la géométrie fine = une question
            # d'ASPECT, à juger dans le film sur tous les logements (il faudra alors donner le drapeau « Nanite » aux matières
            # à l'import : sans lui, une visite livrée en jeu afficherait la matière grise par défaut).
            try:  # (ATELYA_SEANCE_NANITE=1 : la laisser, pour un diagnostic)
                if os.environ.get("ATELYA_SEANCE_NANITE") != "1":
                    monde = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
                    unreal.SystemLibrary.execute_console_command(monde, "r.Nanite 0")
            except Exception:
                unreal.log_warning("ATELYA séance : r.Nanite 0 non passé : " + traceback.format_exc())
            ETAT["pret"] = True
            _ecrire("pret.json", {"recensement_s": round(maintenant - ETAT["debut"], 1), "pid": os.getpid()})
            unreal.log(f"ATELYA séance prête en {maintenant - ETAT['debut']:.0f} s")
            return
        if ETAT["rendu"] is not None:
            return
        commandes = sorted(DOSSIER.glob("commande-*.json"), key=_numero)
        if not commandes:
            return
        chemin = commandes[0]
        numero = _numero(chemin)
        commande = json.loads(chemin.read_text(encoding="utf-8"))
        os.replace(chemin, DOSSIER / f"prise-{numero}.json")
        genre = commande.get("genre")
        if genre == "script":
            _script(numero, commande)
        elif genre == "rendre":
            try:
                _rendre(numero, commande)
            except Exception:
                ETAT["rendu"], ETAT["executeur"], ETAT["file"] = None, None, None
                _repondre(numero, False, erreur=traceback.format_exc())
        elif genre == "quitter":
            _repondre(numero, True)
            unreal.unregister_slate_post_tick_callback(ETAT["poignee"])
            unreal.SystemLibrary.quit_editor()
        else:
            _repondre(numero, False, erreur=f"genre de commande inconnu : {genre}")
    except Exception:
        unreal.log_error("ATELYA séance : " + traceback.format_exc())


DOSSIER.mkdir(parents=True, exist_ok=True)
ETAT["poignee"] = unreal.register_slate_post_tick_callback(_tic)
unreal.log(f"ATELYA séance ouverte : {DOSSIER}")
