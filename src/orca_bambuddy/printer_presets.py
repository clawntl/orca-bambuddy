"""Printer presets that keep the Bambuddy printer agent when the nozzle size changes.

OrcaSlicer's nozzle diameter combo picks the next preset by replacing the old nozzle size in the
selected preset's alias with the new one (PresetBundle::get_similar_printer_preset), and the
alias of a user printer preset is its name (PresetCollection::set_custom_preset_alias), in
2.5.0-alpha to 2.5.3 alike. One user preset per nozzle size, named "<system preset> - Bambuddy",
therefore switches from Bambuddy preset to Bambuddy preset; a single hand-made one falls back to
the system preset of the new size, which has no printer agent. The idea is BamDock's
printer_profiles.py (MIT, see NOTICE).

They also carry Bambuddy's address as the printer's web UI, which adds OrcaSlicer's
"Device (Web)" tab next to the Device tab: with printer agents on, MainFrame::show_device adds
it for a Bambu preset unless PresetBundle::use_bbl_device_tab(), which is false once
"bbl_use_printhost" is on and "print_host_webui" is set (2.5.0-alpha to 2.5.3). The tab is a
PrinterWebView, as for Mainsail: no plugin styling. "print_host" stays empty, so the agent
still connects to the Bambuddy printer, and "printhost_apikey" stays empty: PrinterWebView adds
it as X-API-Key to every request of the page.

The presets are ordinary user preset files in <data dir>/user/<user id>/machine/, which
OrcaSlicer reads at its next start. Such a file needs "version" (PresetCollection::load_presets
refuses one without); a missing .info file is fine for a preset that is not synced yet.
Pure functions: orca_adapter.py collects the presets on the UI thread and calls these.
"""

from __future__ import annotations

import json
import os
import re

from .matching import normalize_model

AGENT_ID = "bambuddy"  # bambu_dialect.AGENT_ID
SUFFIX = " - Bambuddy"
VERSION = "2.5.0.0"
WEB_KEYS = ("bbl_use_printhost", "print_host_webui")
_BAD_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def _model_key(model) -> str:
    short = normalize_model(str(model or ""))
    return (short or "").upper().replace(" ", "").replace("-", "")


def variant_of(preset: dict) -> str | None:
    """The nozzle size a printer preset is for: printer_variant, else a uniform nozzle_diameter."""
    value = str(preset.get("printer_variant") or "").strip()
    if not value:
        sizes = {v.strip() for v in str(preset.get("nozzle_diameter") or "").split(",") if v.strip()}
        value = sizes.pop() if len(sizes) == 1 else ""
    return value if re.fullmatch(r"\d+(\.\d+)?", value) else None


def preset_content(name: str, parent: str, web_url: str = "") -> dict:
    """A user preset that inherits everything from ``parent`` and selects the Bambuddy agent,
    in the form OrcaSlicer writes user presets; with ``web_url``, the Device (Web) tab too."""
    data = {
        "from": "User",
        "inherits": parent,
        "is_custom_defined": "0",
        "name": name,
        "printer_agent": AGENT_ID,
        "printer_settings_id": name,
        "version": VERSION,
    }
    if web_url:
        data.update({"bbl_use_printhost": "1", "print_host_webui": web_url})
    return data


def written_by_plugin(name: str, data) -> bool:
    """Whether a preset file still holds what this plugin writes, for any Bambuddy address (or
    none). OrcaSlicer rewrites a preset the user saves, with many more keys."""
    if not isinstance(data, dict) or not isinstance(data.get("inherits"), str):
        return False
    web = {k: data[k] for k in WEB_KEYS if k in data}
    if web and not (web.get("bbl_use_printhost") == "1" and isinstance(web.get("print_host_webui"), str)):
        return False
    base = {k: v for k, v in data.items() if k not in WEB_KEYS}
    return base == preset_content(name, data["inherits"])


def plan(models, presets: list[dict], on_disk, owned: set[str], web_url: str = "") -> list[dict]:
    """What there is and what is missing, for the Bambuddy printer models ``models``.

    ``presets``: OrcaSlicer's printer presets as {"name", "is_system", "printer_model",
    "printer_variant", "nozzle_diameter", "printer_agent", "print_host_webui"}. ``on_disk``:
    the preset files in the user's machine folder, {name: content or None} (or just names).
    ``owned``: names this plugin created. ``web_url``: Bambuddy's address for Device (Web).
    Rows: {"model", "variant", "parent", "name", "state"}, state one of
    "ready" (loaded, Bambuddy agent and address), "update" (ours, but written for another
    address or none), "restart" (written, OrcaSlicer not restarted yet), "missing" (can be
    created) or "conflict" (that name is taken by another preset).
    """
    contents = on_disk if isinstance(on_disk, dict) else {}
    loaded = {p["name"]: p for p in presets}
    taken = {n.casefold() for n in loaded} | {n.casefold() for n in on_disk}
    rows = []
    for key in sorted({_model_key(m) for m in models} - {""}):
        by_variant: dict[str, list[dict]] = {}
        for p in presets:
            if p.get("is_system") and _model_key(p.get("printer_model")) == key and variant_of(p):
                by_variant.setdefault(variant_of(p), []).append(p)
        for variant in sorted(by_variant, key=float):
            parents = by_variant[variant]
            # Of several system presets of one size, the plain one: "<model> <size> nozzle".
            plain = [p for p in parents if p["name"] == f"{p.get('printer_model')} {variant} nozzle"]
            if len(parents) > 1 and len(plain) != 1:
                continue
            parent = (plain or parents)[0]
            if parent["name"].count(variant) != 1:
                continue  # the nozzle switch could not find the sibling by name
            name = parent["name"] + SUFFIX
            row = {"model": normalize_model(parent.get("printer_model")), "variant": variant,
                   "parent": parent["name"], "name": name}
            data = contents.get(name)
            outdated = (name in owned and written_by_plugin(name, data)
                        and data != preset_content(name, data["inherits"], web_url))
            if name in loaded and loaded[name].get("printer_agent") != AGENT_ID:
                row["state"] = "conflict"
            elif outdated:
                row["state"] = "update"
            elif name in loaded:
                current = not web_url or loaded[name].get("print_host_webui", web_url) == web_url
                row["state"] = "ready" if current else "restart"
            elif name in on_disk:
                row["state"] = "restart" if name in owned else "conflict"
            elif name.casefold() in taken or _BAD_NAME.search(name):
                row["state"] = "conflict"
            else:
                row["state"] = "missing"
            rows.append(row)
    return rows


def machine_dir(user_dir: str) -> str:
    return os.path.join(user_dir, "machine")


def presets_on_disk(user_dir: str) -> dict:
    """{name: parsed content, or None when unreadable} of the user's printer preset files."""
    folder = machine_dir(user_dir)
    try:
        names = [f[:-5] for f in os.listdir(folder) if f.endswith(".json")]
    except OSError:
        return {}
    out = {}
    for name in names:
        try:
            with open(os.path.join(folder, name + ".json"), encoding="utf-8") as f:
                out[name] = json.load(f)
        except (OSError, ValueError):
            out[name] = None
    return out


def create(user_dir: str, rows: list[dict], web_url: str = "") -> list[str]:
    """Write the "missing" rows. Never replaces a file: one that appeared meanwhile is skipped.
    Returns the names written."""
    folder = machine_dir(user_dir)
    os.makedirs(folder, exist_ok=True)
    written = []
    for row in rows:
        if row.get("state") != "missing" or _BAD_NAME.search(row["name"]):
            continue
        path = os.path.join(folder, row["name"] + ".json")
        try:
            with open(path, "x", encoding="utf-8", newline="\n") as f:
                json.dump(preset_content(row["name"], row["parent"], web_url), f, indent=4)
                f.write("\n")
        except FileExistsError:
            continue
        written.append(row["name"])
    return written


def update(user_dir: str, rows: list[dict], web_url: str = "") -> list[str]:
    """Rewrite the "update" rows for ``web_url``, each only if the file still holds what this
    plugin wrote. Returns the names rewritten."""
    done = []
    for row in rows:
        if row.get("state") != "update" or _BAD_NAME.search(row["name"]):
            continue
        path = os.path.join(machine_dir(user_dir), row["name"] + ".json")
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if not written_by_plugin(row["name"], data):
                continue
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                json.dump(preset_content(row["name"], data["inherits"], web_url), f, indent=4)
                f.write("\n")
        except (OSError, ValueError):
            continue
        done.append(row["name"])
    return done


def remove(user_dir: str, names) -> tuple[list[str], list[str]]:
    """Delete presets this plugin wrote, unless they were changed since (OrcaSlicer rewrites a
    preset the user saves). Returns (removed, kept)."""
    removed, kept = [], []
    for name in names:
        if _BAD_NAME.search(name):
            continue
        path = os.path.join(machine_dir(user_dir), name + ".json")
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            removed.append(name)  # already gone
            continue
        except (OSError, ValueError):
            kept.append(name)
            continue
        if not written_by_plugin(name, data):
            kept.append(name)
            continue
        try:
            os.remove(path)
            removed.append(name)
        except OSError:
            kept.append(name)
    return removed, kept
