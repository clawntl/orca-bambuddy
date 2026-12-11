"""Queue, plate and power controls of the Bambuddy tab.

Which controls a queue item gets, and the checks made again right before each write, follow
BamDock's queue_workflow.py, smart_plugs.py and dock.py (MIT, see NOTICE). Bambuddy enforces the
permissions itself; the checks here only keep buttons away from users who cannot use them and
stop a write that no longer fits what the page showed. Every write is a single request that is
never retried: a timeout may still have reached the printer.
"""

from __future__ import annotations

import hashlib
import json
import math
import re

from .bambuddy import BambuddyClient, BambuddyError
from .matching import models_compatible

TERMINAL = ("completed", "failed", "skipped", "cancelled")
# A printer in one of these states is busy: never cut its power.
BUSY_STATES = {"RUNNING", "PRINTING", "PAUSE", "PAUSED", "PREPARE", "PREPARING", "SLICING"}
# The options a retried item takes over from the original (PrintQueueItemCreate, Bambuddy 1.2.5.7
# and 1.3.2). nozzle_mapping is left out: Bambuddy works it out again for the new run.
RETRY_KEYS = (
    "printer_id", "target_model", "target_location", "plate_id", "require_previous_success", "auto_off_after",
    "ams_mapping", "nozzle_rack_choice", "bed_levelling", "flow_cali", "vibration_cali", "layer_inspect",
    "timelapse", "use_ams", "nozzle_offset_cali", "confirm_outcome", "preheat_override",
    "preheat_chamber_target_override", "cost_center_id",
)
_HELD = re.compile(r"previous.*(fail|abort)", re.IGNORECASE)


class ActionError(Exception):
    """A control that cannot run; the message is for the user."""


# ---- who may do what --------------------------------------------------------------


def identity(client: BambuddyClient) -> dict:
    """{"id", "permissions", "open"}; "open" when the server has authentication turned off.
    Only these fields are kept from /auth/me (it also carries e-mail and group details)."""
    if not client.auth_status().get("auth_enabled"):
        return {"id": None, "permissions": [], "open": True}
    me = client.me()
    return {"id": me.get("id"), "permissions": sorted(set(me.get("permissions") or [])), "open": False}


def can(ident: dict, permission: str) -> bool:
    return bool(ident.get("open")) or permission in (ident.get("permissions") or ())


def owns(item: dict, ident: dict) -> bool:
    """May change this item: queue:update_all, or queue:update_own on an item of one's own."""
    if can(ident, "queue:update_all"):
        return True
    owner = item.get("created_by_id")
    return can(ident, "queue:update_own") and owner is not None and owner == ident.get("id")


def held(item: dict) -> bool:
    """Waiting because "only if the previous print succeeded" and the previous one did not."""
    reason = str(item.get("waiting_reason") or item.get("error_message") or "")
    return item.get("status") == "pending" and bool(item.get("require_previous_success")) and bool(_HELD.search(reason))


def item_controls(item: dict, ident: dict) -> list[str]:
    status = item.get("status")
    mine = owns(item, ident)
    single = not item.get("variants")  # an item with variants picks its file per printer
    controls = []
    if status == "pending":
        if mine and item.get("manual_start"):
            controls.append("start")
        if mine and single and item.get("sliced_for_model"):
            controls.append("move")
        if held(item) and can(ident, "queue:update_all"):
            controls.append("resume")
        if mine:
            controls.append("cancel")
    elif status == "printing" and mine:
        controls.append("stop")
    elif (status in ("failed", "cancelled") and mine and single and can(ident, "queue:create")
          and (item.get("library_file_id") or item.get("archive_id"))):
        controls.append("retry")
    return controls


# ---- the queue ------------------------------------------------------------------------


def active(client: BambuddyClient) -> list[dict]:
    """Printing items first, then pending ones in queue order. Two requests: Bambuddy 1.2.5.7
    filters on a single status only."""
    printing = client.queue_items("printing")
    pending = sorted(client.queue_items("pending"), key=lambda i: (i.get("position") or 0, i.get("id") or 0))
    return printing + pending


def order_token(items: list[dict]) -> str:
    """Fingerprint of the pending order the page shows; a reorder against another one is refused."""
    rows = [
        (i.get("id"), i.get("position"), i.get("printer_id"), i.get("target_model"), i.get("batch_id"))
        for i in items
        if i.get("status") == "pending"
    ]
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()[:16]


def _reorder(client: BambuddyClient, ident: dict, order: list, token: str) -> str:
    if not can(ident, "queue:update_all"):
        raise ActionError("Reordering the queue needs the queue:update_all permission.")
    items = active(client)
    pending = [i for i in items if i.get("status") == "pending"]
    if token != order_token(items) or sorted(order) != sorted(i["id"] for i in pending):
        raise ActionError("The queue changed in the meantime; check the new order and try again.")
    batches: dict = {}
    for n, item_id in enumerate(order):
        batch = next(i.get("batch_id") for i in pending if i["id"] == item_id)
        if batch is not None:
            batches.setdefault(batch, []).append(n)
    if any(pos[-1] - pos[0] + 1 != len(pos) for pos in batches.values()):
        raise ActionError("The copies of a batch stay together; move the whole batch.")
    client.reorder_queue(order)
    return "Queue order saved."


def _move(client: BambuddyClient, item: dict, printers: list[dict], printer_id, target_model) -> str:
    if bool(printer_id) == bool(target_model):
        raise ActionError("Choose a printer or a printer model.")
    sliced = item.get("sliced_for_model")
    if printer_id:
        printer = next((p for p in printers if p["id"] == printer_id and p.get("is_active", True)), None)
        if printer is None:
            raise ActionError("That printer is no longer in Bambuddy.")
        if models_compatible(sliced, printer.get("model")) is not True:
            raise ActionError(f"This plate was sliced for {sliced}; {printer.get('name')} is a {printer.get('model')}.")
        label = printer.get("name") or f"printer {printer_id}"
    else:
        if models_compatible(sliced, target_model) is not True:
            raise ActionError(f"This plate was sliced for {sliced}, not for {target_model}.")
        label = f"any {target_model}"
    # A new printer invalidates the slot mapping. Bambuddy maps the slots again at dispatch;
    # the item waits for a manual start so nothing starts unseen on another printer.
    client.update_queue_item(item["id"], {
        "printer_id": printer_id or None, "target_model": None if printer_id else target_model,
        "target_location": None, "manual_start": True, "ams_mapping": None, "nozzle_mapping": None,
        "nozzle_rack_choice": None, "filament_overrides": None,
    })
    return f"Moved to {label}; it waits for a manual start."


def _retry(client: BambuddyClient, item: dict) -> str:
    try:
        if item.get("library_file_id"):
            client.library_file(item["library_file_id"])
        else:
            client.archive(item["archive_id"])
    except BambuddyError as e:
        if e.status == 404:
            raise ActionError("The file of this print is no longer in Bambuddy.") from None
        raise
    payload = {k: item[k] for k in RETRY_KEYS if item.get(k) is not None}
    source = {"library_file_id": item["library_file_id"]} if item.get("library_file_id") else {"archive_id": item["archive_id"]}
    payload.update(source, manual_start=True, quantity=1)
    new = client.create_queue_item(payload)
    return f"Queued again (#{new.get('id')}); it waits for a manual start."


def queue_action(client: BambuddyClient, ident: dict, data: dict, printers: list[dict]) -> str:
    """Run one queue control the page asked for. Returns the message for the user."""
    action = data.get("action")
    if action == "reorder":
        order = data.get("order")
        if not isinstance(order, list) or not all(type(i) is int for i in order):
            raise ActionError("Invalid queue order.")
        return _reorder(client, ident, order, str(data.get("token") or ""))
    item_id = data.get("item_id")
    if type(item_id) is not int or item_id < 1:
        raise ActionError("Invalid queue item.")
    item = client.queue_item(item_id)  # fresh: the page's copy may be seconds old
    if action not in item_controls(item, ident):
        raise ActionError("That is no longer possible for this item; the queue has been refreshed.")
    if action in ("start", "cancel", "stop"):
        client.queue_action(item_id, action)
        return {"start": "Started.", "cancel": "Cancelled.", "stop": "Stop sent to the printer."}[action]
    if action == "move":
        return _move(client, item, printers, data.get("printer_id"), data.get("target_model"))
    if action == "resume":
        client.resume_queue(printer_id=item.get("printer_id"), target_model=item.get("target_model"))
        return "Queue resumed."
    return _retry(client, item)


def compatible_targets(item: dict, printers: list[dict]) -> list[dict]:
    """Where a pending item can be moved: printers of its model, other than the current one."""
    sliced = item.get("sliced_for_model")
    return [
        {"printer_id": p["id"], "label": p.get("name") or str(p["id"])}
        for p in printers
        if p.get("is_active", True) and p["id"] != item.get("printer_id") and models_compatible(sliced, p.get("model")) is True
    ]


# ---- plate and power ---------------------------------------------------------------------


def clear_plate(client: BambuddyClient, ident: dict, printer_id: int) -> str:
    if not can(ident, "printers:clear_plate"):
        raise ActionError("Confirming a cleared plate needs the Control Printer permission.")
    if client.printer_status(printer_id).get("awaiting_plate_clear") is not True:
        raise ActionError("This printer is not waiting for a cleared plate.")
    client.clear_plate(printer_id)
    return "Plate marked as cleared; the queue continues."


def controllable(plug: dict) -> bool:
    """Bambuddy switches Tasmota and Home Assistant plugs; MQTT plugs only report, and a Home
    Assistant script or automation is not a switch."""
    return (plug.get("enabled") is not False
            and plug.get("plug_type", "tasmota") in ("tasmota", "homeassistant")
            and not str(plug.get("ha_entity_id") or "").startswith(("script.", "automation.")))


def plug_view(client: BambuddyClient, printer_id: int) -> dict | None:
    """The printer's smart plug for the page, or None. Only display fields: a plug's
    configuration can hold credentials."""
    try:
        plug = client.printer_smart_plug(printer_id)
    except BambuddyError:
        return None  # optional: no plug, no permission or an older server
    if not plug or plug.get("printer_id") != printer_id:
        return None
    try:
        status = client.smart_plug_status(plug["id"])
    except BambuddyError:
        status = {"reachable": False}
    reachable = status.get("reachable") is True
    power = (status.get("energy") or {}).get("power")
    if not reachable or type(power) not in (int, float) or not math.isfinite(power) or power < 0:
        power = None
    return {
        "id": plug["id"],
        "name": plug.get("name") or "Smart plug",
        "state": status.get("state") if reachable and status.get("state") in ("ON", "OFF") else None,
        "reachable": reachable,
        "controllable": controllable(plug),
        "power_w": power,
    }


def switch_power(client: BambuddyClient, ident: dict, printer_id: int, plug_id: int, on: bool,
                 printers: list[dict]) -> str:
    if not can(ident, "smart_plugs:control"):
        raise ActionError("Switching printer power needs the Control Printer permission.")
    if not any(p["id"] == printer_id and p.get("is_active", True) for p in printers):
        raise ActionError("That printer is no longer in Bambuddy.")
    # Only the plug assigned to this printer, never a plug id taken from the page alone.
    plug = client.printer_smart_plug(printer_id)
    if not plug or plug.get("id") != plug_id or plug.get("printer_id") != printer_id or not controllable(plug):
        raise ActionError("This printer has no plug Bambuddy can switch.")
    if client.smart_plug_status(plug_id).get("reachable") is not True:
        raise ActionError("The smart plug does not answer.")
    if not on:
        state = str(client.printer_status(printer_id).get("state") or "").upper()
        if state in BUSY_STATES:
            raise ActionError("The printer is busy; it is not switched off during a print.")
    result = client.control_smart_plug(plug_id, "on" if on else "off")
    if isinstance(result, dict) and result.get("success") is False:
        raise ActionError("Bambuddy could not switch the plug.")
    return "Printer switched on." if on else "Printer switched off."
