# Created by Zehui Wu (吴泽荟) on 2026/12/19.

"""Path configuration for every prototype script in this repo.

All locations are resolved from environment variables so the repo is portable.
Override any of them without editing scripts:

    ARP_REC_ROOT   recording dataset root (contains ZOOM0041..0046/split)
    ARP_KIT_CLEAN  path to ElectricPipaKit 2.0.0 clean.json
    ARP_WORK       working directory for generated audio / intermediate data
    ARP_STAGE3     stage-3 split root (defaults to <REC_ROOT>/ZOOM0041/split)

Defaults assume the standard sibling layout:

    Downloads/wzh/
        ElectricPipa/Recordings/              <- ARP_REC_ROOT
        ElectricPipa-Modal/modal-fitting/2.0.0/...     <- ARP_KIT_CLEAN (.../clean.json)
        ElectricPipa-Modal/attack-enhancement/data/ <- ARP_WORK (this repo's data/)

Everything generated or shipped lives under WORK. Files shipped in the repo
(transient/*.npy, meta*.json, all_notes/manifest.json, clean.json) are already
in data/; generated audio (v20_all, final6, param_trio, ...) is gitignored.
Generate v20_all/*.wav with render_v20_all.swift before the batch scripts;
see README "Reproduction".
"""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

REC_ROOT = Path(os.environ.get(
    "ARP_REC_ROOT", str(REPO.parent.parent / "ElectricPipa" / "Recordings")))
KIT_CLEAN = os.environ.get(
    "ARP_KIT_CLEAN",
    str(REPO.parent / "modal-fitting" / "2.0.0" / "Sources" / "ElectricPipaKit" /
        "Resources" / "clean.json"))
WORK = Path(os.environ.get("ARP_WORK", str(REPO / "data")))
STAGE3 = os.environ.get("ARP_STAGE3", str(REC_ROOT / "ZOOM0041" / "split"))


def under(name):
    """A directory under WORK, created on demand."""
    p = WORK / name
    p.mkdir(parents=True, exist_ok=True)
    return str(p)


# Shipped curated audio (committed in this repo, not generated)
AUDIO = str(REPO / "audio")
AUDIO_FINAL6 = AUDIO + "/final6_ABC"
AUDIO_NOTES_AB = AUDIO + "/notes_AB"
AUDIO_TRIO = AUDIO + "/parameterization_trio"
AUDIO_CLEAN_SUB = AUDIO + "/clean_substitute"

# Shipped intermediate data (under WORK by default)
DATA = str(WORK)
TRANSIENT = under("transient")
ALL_NOTES = under("all_notes")

# Generated audio directories (under WORK)
V20_ALL = under("v20_all")
V20_V10 = under("v20_v10")
V20 = under("v20")
APP = under("app")
PARAM_TRIO = under("param_trio")
FINAL = under("final")
FINAL2 = under("final2")
FINAL3 = under("final3")
FINAL4 = under("final4")
FINAL5 = under("final5")
FINAL6 = under("final6")
CLEAN_SUB = under("clean_sub")
BLEND = under("blend")

BATCH_ZOOMS = ["ZOOM0041", "ZOOM0042", "ZOOM0043", "ZOOM0044", "ZOOM0045", "ZOOM0046"]
POS_ORDER = ["open", "xiang5", "pin01", "pin03", "pin06", "pin09",
             "pin12", "pin15", "pin18", "pin21", "pin24"]
POS_FRET = {"open": 0, "xiang5": 5, "pin01": 7, "pin03": 9, "pin06": 12,
            "pin09": 15, "pin12": 18, "pin15": 21, "pin18": 24, "pin21": 27, "pin24": 31}
