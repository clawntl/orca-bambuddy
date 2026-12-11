import json
import os
import shutil
import tempfile
import unittest
import urllib.parse
from types import SimpleNamespace

from fakes import FIXTURES, FakeHost, FakeServer, bambuddy_routes

from orca_bambuddy import bambu_dialect as bd
from orca_bambuddy import control, printer_presets
from orca_bambuddy import service as svc
from orca_bambuddy.bambuddy import BambuddyClient, Connection

X1C_FILE = os.path.join(FIXTURES, "cube_x1c.gcode.3mf")
ALL = ["queue:update_all", "queue:update_own", "queue:create", "printers:clear_plate", "smart_plugs:read", "smart_plugs:control"]


def item(id, status="pending", **kw):
    return {"id": id, "status": status, "position": id, "created_by_id": 7, "sliced_for_model": "X1C",
            "printer_id": 1, "library_file_id": 10 + id, "archive_name": f"part{id}", **kw}


class RulesTest(unittest.TestCase):
    me = {"id": 7, "permissions": ["queue:update_own", "queue:create"], "open": False}
    admin = {"id": 1, "permissions": ["queue:update_all", "queue:create"], "open": False}

    def test_own_items_only_with_update_own(self):
        self.assertEqual(control.item_controls(item(1, manual_start=True), self.me), ["start", "move", "cancel"])
        self.assertEqual(control.item_controls(item(1, created_by_id=8), self.me), [])
        self.assertEqual(control.item_controls(item(1, created_by_id=None), self.me), [])
        self.assertEqual(control.item_controls(item(1, created_by_id=8), self.admin), ["move", "cancel"])

    def test_printing_failed_and_held(self):
        self.assertEqual(control.item_controls(item(1, "printing"), self.me), ["stop"])
        self.assertEqual(control.item_controls(item(1, "failed"), self.me), ["retry"])
        self.assertEqual(control.item_controls(item(1, "completed"), self.me), [])
        self.assertEqual(control.item_controls(item(1, "failed", library_file_id=None), self.me), [])
        held = item(1, require_previous_success=True, waiting_reason="Previous print failed")
        self.assertIn("resume", control.item_controls(held, self.admin))
        self.assertNotIn("resume", control.item_controls(held, self.me))

    def test_items_with_variants_are_not_moved_or_retried(self):
        self.assertEqual(control.item_controls(item(1, variants=[{"id": 1}]), self.me), ["cancel"])
        self.assertEqual(control.item_controls(item(1, "failed", variants=[{"id": 1}]), self.me), [])

    def test_open_server_allows_everything(self):
        anyone = {"id": None, "permissions": [], "open": True}
        self.assertEqual(control.item_controls(item(1, created_by_id=None, manual_start=True), anyone), ["start", "move", "cancel"])

    def test_plugs_that_can_be_switched(self):
        self.assertTrue(control.controllable({"plug_type": "tasmota"}))
        self.assertFalse(control.controllable({"plug_type": "mqtt"}))
        self.assertFalse(control.controllable({"plug_type": "homeassistant", "ha_entity_id": "script.off"}))
        self.assertFalse(control.controllable({"plug_type": "tasmota", "enabled": False}))


class Fake:
    """A Bambuddy with a queue, a plug and a plate to clear."""

    def __init__(self, perms=ALL, auth=True):
        self.server = FakeServer()
        self.state = bambuddy_routes(self.server, permissions=perms, auth_enabled=auth)
        self.server.route("GET", "/api/v1/auth/me", body={"id": 7, "username": "me", "email": "x@y", "permissions": perms})
        self.items = {1: item(1, "printing", position=0), 2: item(2, manual_start=True), 3: item(3, batch_id=None),
                      4: item(4, "failed")}
        self.writes = []
        r = self.server.routes

        def queue_list(req):
            status = urllib.parse.parse_qs(urllib.parse.urlsplit(req["path"]).query).get("status", [None])[0]
            return 200, {}, [i for i in self.items.values() if status in (None, i["status"])]

        def write(name):
            def fn(req):
                self.writes.append((name, req["path"], json.loads(req["body"] or b"null")))
                return 200, {}, {"success": True, "id": 99}
            return fn

        r[("GET", "/api/v1/queue/")] = queue_list
        for i in self.items:
            r[("GET", f"/api/v1/queue/{i}")] = (lambda n: lambda req: (200, {}, self.items[n]))(i)
            for a in ("start", "cancel", "stop"):
                r[("POST", f"/api/v1/queue/{i}/{a}")] = write(a)
            r[("PATCH", f"/api/v1/queue/{i}")] = write("patch")
            r[("GET", f"/api/v1/library/files/{10 + i}")] = (lambda n: lambda req: (200, {}, {"id": 10 + n}))(i)
        r[("POST", "/api/v1/queue/reorder")] = write("reorder")
        r[("POST", "/api/v1/queue/printer/1/resume")] = write("resume")
        r[("POST", "/api/v1/queue/")] = write("create")
        r[("GET", "/api/v1/queue/history")] = lambda req: (200, {}, {"items": [self.items[4]], "total": 1})
        self.status = {"id": 1, "connected": True, "state": "FINISH", "awaiting_plate_clear": True}
        r[("GET", "/api/v1/printers/1/status")] = lambda req: (200, {}, self.status)
        r[("POST", "/api/v1/printers/1/clear-plate")] = write("clear")
        self.server.route("GET", "/api/v1/settings/ui-preferences", body={"require_plate_clear": True})
        self.server.route("GET", "/api/v1/smart-plugs/by-printer/1",
                          body={"id": 5, "printer_id": 1, "name": "Plug", "plug_type": "tasmota", "password": "secret"})
        self.server.route("GET", "/api/v1/smart-plugs/5/status", body={"state": "ON", "reachable": True, "energy": {"power": 87.5}})
        r[("POST", "/api/v1/smart-plugs/5/control")] = write("plug")
        self.server.route("GET", "/api/v1/library/folders",
                          body=[{"id": 1, "name": "Prints", "parent_id": None, "children": [
                              {"id": 2, "name": "Brackets", "parent_id": 1, "children": []},
                              {"id": 3, "name": "NAS", "parent_id": 1, "external_readonly": True, "children": []}]}])
        self.server.route("GET", "/api/v1/settings/ui-flags", body={"billing_enabled": False})


class ServiceActionsTest(unittest.TestCase):
    def setUp(self):
        self.fake = Fake()
        self.host = FakeHost()
        self.storage = tempfile.mkdtemp()
        self.service = svc.Service(self.host, self.storage)
        self.service.configure({"base_url": self.fake.server.url, "api_key": "k"})

    def tearDown(self):
        self.service.stop()
        self.fake.server.close()
        shutil.rmtree(self.storage, ignore_errors=True)

    def act(self, **data):
        data.setdefault("request_id", os.urandom(4).hex())
        self.service.queue_action(data)
        return self.host.last("action_result")

    def test_queue_view(self):
        self.service.queue_refresh()
        q = self.host.last("queue")
        self.assertEqual([i["id"] for i in q["items"]], [1, 2, 3])
        self.assertTrue(q["can_reorder"])
        self.assertEqual(q["items"][1]["controls"], ["start", "move", "cancel"])
        self.assertEqual(q["items"][1]["name"], "part2")

    def test_start_cancel_and_double_click(self):
        self.assertTrue(self.act(action="start", item_id=2)["ok"])
        r = self.act(action="cancel", item_id=3)
        self.assertFalse(r["ok"])  # not confirmed
        self.assertTrue(self.act(action="cancel", item_id=3, confirmed=True)["ok"])
        before = len(self.fake.writes)
        self.host.page.clear()
        self.service.queue_action({"action": "start", "item_id": 2, "request_id": "same"})
        self.service.queue_action({"action": "start", "item_id": 2, "request_id": "same"})
        self.assertEqual(len(self.fake.writes), before + 1)
        self.assertEqual([w[0] for w in self.fake.writes[:2]], ["start", "cancel"])

    def test_a_control_the_item_no_longer_has_is_refused(self):
        r = self.act(action="start", item_id=3)  # not a manual-start item
        self.assertFalse(r["ok"])
        self.assertEqual(self.fake.writes, [])

    def test_reorder_needs_the_current_order(self):
        self.service.queue_refresh()
        token = self.host.last("queue")["token"]
        self.assertFalse(self.act(action="reorder", order=[3, 2], token="old")["ok"])
        self.assertFalse(self.act(action="reorder", order=[3], token=token)["ok"])
        self.assertTrue(self.act(action="reorder", order=[3, 2], token=token)["ok"])
        self.assertEqual(self.fake.writes[-1][2], {"items": [{"id": 3, "position": 1}, {"id": 2, "position": 2}]})

    def test_batches_stay_together(self):
        self.fake.items[2]["batch_id"] = self.fake.items[3]["batch_id"] = 9
        self.fake.items[5] = item(5)
        self.fake.server.routes[("GET", "/api/v1/queue/5")] = lambda req: (200, {}, self.fake.items[5])
        self.service.queue_refresh()
        token = self.host.last("queue")["token"]
        r = self.act(action="reorder", order=[2, 5, 3], token=token)
        self.assertFalse(r["ok"])
        self.assertIn("batch", r["message"])

    def test_move_to_a_printer_of_the_same_model(self):
        r = self.act(action="move", item_id=2, printer_id=2)
        self.assertTrue(r["ok"], r)
        name, path, body = self.fake.writes[-1]
        self.assertEqual((name, body["printer_id"], body["manual_start"], body["ams_mapping"]), ("patch", 2, True, None))
        self.assertFalse(self.act(action="move", item_id=2, printer_id=3)["ok"])  # an A1 mini

    def test_retry_copies_the_options(self):
        self.fake.items[4].update(bed_levelling=False, cost_center_id=3, nozzle_mapping=[1], auto_off_after=True)
        r = self.act(action="retry", item_id=4, from_history=True)
        self.assertTrue(r["ok"], r)
        body = self.fake.writes[-1][2]
        self.assertEqual((body["library_file_id"], body["manual_start"], body["cost_center_id"], body["auto_off_after"]), (14, True, 3, True))
        self.assertNotIn("nozzle_mapping", body)
        self.assertEqual(self.host.last("history")["items"][0]["id"], 4)

    def test_history_on_bambuddy_1_2(self):
        self.fake.server.route("GET", "/api/v1/queue/history", status=422, body={"detail": "bad id"})
        self.service.queue_history(0)
        self.assertIn("1.3", self.host.last("history")["error"])

    def test_printer_cards_have_slots_plate_and_power(self):
        self.service.refresh_status(True)
        p = next(p for p in self.host.last("printers")["printers"] if p["id"] == 1)
        self.assertTrue(p["can_clear_plate"])
        self.assertEqual(p["power"], {"id": 5, "name": "Plug", "state": "ON", "reachable": True, "controllable": True, "power_w": 87.5})
        self.assertNotIn("secret", json.dumps(self.host.page))

    def test_clear_plate_and_power(self):
        self.service.printer_action({"action": "clear_plate", "printer_id": 1, "confirmed": True, "request_id": "a"})
        self.assertTrue(self.host.last("action_result")["ok"])
        self.service.printer_action({"action": "power_off", "printer_id": 1, "plug_id": 5, "confirmed": True, "request_id": "b"})
        self.assertTrue(self.host.last("action_result")["ok"])
        self.assertEqual(self.fake.writes[-1][2], {"action": "off"})

    def test_no_power_off_while_printing_and_no_foreign_plug(self):
        self.fake.status["state"] = "RUNNING"
        self.service.printer_action({"action": "power_off", "printer_id": 1, "plug_id": 5, "confirmed": True, "request_id": "a"})
        self.assertIn("busy", self.host.last("action_result")["message"])
        self.service.printer_action({"action": "power_on", "printer_id": 1, "plug_id": 6, "confirmed": True, "request_id": "b"})
        self.assertFalse(self.host.last("action_result")["ok"])
        self.assertEqual(self.fake.writes, [])

    def test_without_permissions_nothing_is_offered(self):
        self.fake.server.route("GET", "/api/v1/auth/me", body={"id": 7, "permissions": ["printers:read", "queue:read"]})
        self.service.configure({"base_url": self.fake.server.url, "api_key": "k"})
        self.service.refresh_status(True)
        p = next(p for p in self.host.last("printers")["printers"] if p["id"] == 1)
        self.assertEqual((p["can_clear_plate"], p["power"], p["can_switch_power"]), (False, None, False))
        self.service.queue_refresh()
        self.assertTrue(all(i["controls"] == [] for i in self.host.last("queue")["items"]))


class SendOptionsTest(unittest.TestCase):
    def setUp(self):
        self.fake = Fake()
        self.host = FakeHost()
        self.storage = tempfile.mkdtemp()
        self.service = svc.Service(self.host, self.storage)
        self.service.configure({"base_url": self.fake.server.url, "api_key": "k"})
        self.uploads = []
        self.fake.server.routes[("POST", "/api/v1/library/files")] = self.upload

    def upload(self, req):
        self.uploads.append(req["path"])
        return 200, {}, {"id": 50 + len(self.uploads), "duplicate_of": None}

    def tearDown(self):
        self.service.stop()
        self.fake.server.close()
        shutil.rmtree(self.storage, ignore_errors=True)

    def test_folders_billing_and_plug(self):
        o = self.service.send_options(1)
        self.assertEqual(o["folders"], [{"id": 1, "label": "Prints"}, {"id": 2, "label": "Prints / Brackets"}])
        self.assertEqual(o["billing"], {"enabled": False, "cost_centers": []})
        self.assertEqual(o["plug"]["id"], 5)

    def test_cost_centres_this_key_may_use(self):
        self.fake.server.route("GET", "/api/v1/settings/ui-flags", body={"billing_enabled": True})
        self.fake.server.route("GET", "/api/v1/finance/cost-centers/mine", body=[
            {"id": 1, "name": "Lab", "is_active": True, "can_print": True},
            {"id": 2, "name": "Old", "is_active": False, "can_print": True}])
        self.assertEqual(self.service.send_options()["billing"], {"enabled": True, "cost_centers": [{"id": 1, "name": "Lab"}]})

    def test_older_server_without_flags(self):
        self.fake.server.route("GET", "/api/v1/settings/ui-flags", status=404, body={"detail": "Not Found"})
        self.fake.server.route("GET", "/api/v1/library/folders", status=403, body={"detail": "no"})
        o = self.service.send_options()
        self.assertEqual((o["folders"], o["billing"]["enabled"]), ([], False))

    def test_page_send_with_folder_cost_centre_and_power_off(self):
        done = []
        self.host.post_page = lambda m: done.append(m)
        job = svc.SendJob(path=X1C_FILE, action="print", printer_id=1, label="X1C Office",
                          options=svc.choice_options({"cost_center_id": 3, "auto_off_after": True}, "print"),
                          folder_id=svc.choice_folder({"folder_id": 2}))
        r = self.service.send(job, lambda *a: None)
        self.assertTrue(r["ok"], r)
        self.assertIn("folder_id=2", self.uploads[0])
        q = self.fake.writes[-1][2]
        self.assertEqual((q["cost_center_id"], q["auto_off_after"]), (3, True))

    def test_store_only_takes_no_queue_options(self):
        self.assertEqual(svc.choice_options({"cost_center_id": 3, "auto_off_after": True}, "store"), {})
        self.assertEqual(svc.choice_folder({"folder_id": "2"}), 0)

    def test_same_file_in_another_folder_is_uploaded_again(self):
        self.fake.server.route("GET", "/api/v1/library/files/51", body={"id": 51, "folder_id": 0, "file_hash": svc.sha256_of(X1C_FILE)})
        self.service._upload(self.service.client, X1C_FILE, "a.gcode.3mf", lambda *a: None, lambda: False, 0)
        self.service._upload(self.service.client, X1C_FILE, "a.gcode.3mf", lambda *a: None, lambda: False, 2)
        self.assertEqual(len(self.uploads), 2)

    def test_print_button_asks_when_billing_needs_a_cost_centre(self):
        self.fake.server.route("GET", "/api/v1/settings/ui-flags", body={"billing_enabled": True})
        self.fake.server.route("GET", "/api/v1/finance/cost-centers/mine", body=[{"id": 4, "name": "Lab"}])
        self.service.configure({"base_url": self.fake.server.url, "api_key": "k", "ask_action": False, "default_action": "queue"})
        self.assertTrue(self.service.ensure_started())
        self.service.agent.callbacks["ssdp"] = lambda record: None
        self.service.agent_announce()
        asked = []

        def choose(default, options):
            asked.append(options)
            return {**options["preset"], "cost_center_id": 4, "folder_id": 2}

        params = SimpleNamespace(dev_id="bambuddy-00M01", filename=X1C_FILE, plate_index=1, task_bed_leveling=True,
                                 task_flow_cali=False, task_vibration_cali=False, task_layer_inspect=False,
                                 task_record_timelapse=False, task_use_ams=True, ams_mapping="[0]", project_name="cube")
        code = self.service.agent_job("send", params, lambda *a: None, lambda: False, choose)
        self.assertEqual(code, bd.OK)
        self.assertEqual(len(asked), 1)
        self.assertEqual([f["id"] for f in asked[0]["folders"]], [1, 2])
        self.assertEqual(self.fake.writes[-1][2]["cost_center_id"], 4)
        self.assertIn("folder_id=2", self.uploads[-1])


class SlotsViewTest(unittest.TestCase):
    def test_names_from_slot_presets_and_active_slot(self):
        status = {"ams": [{"id": 0, "tray": [{"id": 0, "tray_type": "PLA", "tray_color": "FF0000FF", "tray_sub_brands": "PLA Basic"},
                                             {"id": 1}]}],
                  "vt_tray": [{"id": 254, "tray_type": "PETG", "tray_color": "00FF00FF"}], "tray_now": 0}
        presets = {"1": {"ams_id": 0, "tray_id": 1, "preset_name": "Ghost"},
                   "0": {"ams_id": 0, "tray_id": 0, "preset_name": "Elegoo PLA @System"}}
        slots = svc.slots_view(status, presets)
        self.assertEqual([(s["label"], s["name"], s["active"], s["empty"]) for s in slots],
                         [("A1", "Elegoo PLA", True, False), ("A2", "", False, True), ("Ext", "PETG", False, False)])
        self.assertEqual(slots[0]["color"], "#FF0000")


class PrinterPresetsTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    presets = [
        {"name": f"Bambu Lab P1S {v} nozzle", "is_system": True, "printer_model": "Bambu Lab P1S", "printer_variant": v,
         "nozzle_diameter": v, "printer_agent": ""} for v in ("0.2", "0.4", "0.6", "0.8")
    ] + [{"name": "Bambu Lab X1 Carbon 0.4 nozzle", "is_system": True, "printer_model": "Bambu Lab X1 Carbon",
          "printer_variant": "0.4", "nozzle_diameter": "0.4", "printer_agent": ""}]

    def test_one_preset_per_nozzle_size_that_the_switch_finds(self):
        rows = printer_presets.plan(["P1S"], self.presets, set(), set())
        self.assertEqual([r["name"] for r in rows], [f"Bambu Lab P1S {v} nozzle - Bambuddy" for v in ("0.2", "0.4", "0.6", "0.8")])
        self.assertTrue(all(r["state"] == "missing" for r in rows))
        # get_similar_printer_preset replaces the old size in the alias (the name) with the new one.
        self.assertEqual(rows[1]["name"].replace("0.4", "0.6"), rows[2]["name"])

    def test_create_then_states(self):
        rows = printer_presets.plan(["P1S", "X1C"], self.presets, set(), set())
        written = printer_presets.create(self.dir, rows)
        self.assertEqual(len(written), 5)
        with open(os.path.join(self.dir, "machine", "Bambu Lab P1S 0.4 nozzle - Bambuddy.json"), encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual((data["inherits"], data["printer_agent"], data["from"], data["version"]),
                         ("Bambu Lab P1S 0.4 nozzle", "bambuddy", "User", "2.5.0.0"))
        on_disk = printer_presets.presets_on_disk(self.dir)
        rows = printer_presets.plan(["P1S"], self.presets, on_disk, set(written))
        self.assertEqual({r["state"] for r in rows}, {"restart"})
        loaded = self.presets + [{"name": "Bambu Lab P1S 0.4 nozzle - Bambuddy", "is_system": False, "printer_agent": "bambuddy"}]
        self.assertEqual(printer_presets.plan(["P1S"], loaded, on_disk, set(written))[1]["state"], "ready")
        self.assertEqual(printer_presets.create(self.dir, rows), [])  # never overwrites

    def test_a_users_own_preset_of_that_name_is_left_alone(self):
        loaded = self.presets + [{"name": "Bambu Lab P1S 0.4 nozzle - Bambuddy", "is_system": False, "printer_agent": ""}]
        self.assertEqual(printer_presets.plan(["P1S"], loaded, set(), set())[1]["state"], "conflict")
        self.assertEqual(printer_presets.plan(["P1S"], self.presets, {"Bambu Lab P1S 0.6 nozzle - Bambuddy"}, set())[2]["state"], "conflict")

    def test_remove_keeps_edited_presets(self):
        rows = printer_presets.plan(["X1C", "P1S"], self.presets, set(), set())
        written = printer_presets.create(self.dir, rows)
        edited = os.path.join(self.dir, "machine", "Bambu Lab P1S 0.2 nozzle - Bambuddy.json")
        with open(edited, encoding="utf-8") as f:
            data = json.load(f)
        data["printable_height"] = "240"
        with open(edited, "w", encoding="utf-8") as f:
            json.dump(data, f)
        removed, kept = printer_presets.remove(self.dir, written)
        self.assertEqual(kept, ["Bambu Lab P1S 0.2 nozzle - Bambuddy"])
        self.assertEqual(len(removed), 4)
        self.assertEqual(set(printer_presets.presets_on_disk(self.dir)), {"Bambu Lab P1S 0.2 nozzle - Bambuddy"})


class DeviceWebTest(unittest.TestCase):
    URL = "http://bambuddy.example.com/"
    presets = PrinterPresetsTest.presets

    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def read(self, name):
        with open(os.path.join(self.dir, "machine", name + ".json"), encoding="utf-8") as f:
            return json.load(f)

    def test_new_presets_carry_the_web_ui(self):
        rows = printer_presets.plan(["P1S"], self.presets, {}, set(), self.URL)
        printer_presets.create(self.dir, rows, self.URL)
        data = self.read("Bambu Lab P1S 0.4 nozzle - Bambuddy")
        self.assertEqual((data["bbl_use_printhost"], data["print_host_webui"]), ("1", self.URL))
        self.assertNotIn("print_host", data)
        self.assertNotIn("printhost_apikey", data)

    def test_older_presets_are_updated_and_edited_ones_left_alone(self):
        rows = printer_presets.plan(["P1S"], self.presets, {}, set())
        owned = set(printer_presets.create(self.dir, rows))  # 0.6.0: no web UI
        edited = os.path.join(self.dir, "machine", "Bambu Lab P1S 0.2 nozzle - Bambuddy.json")
        data = self.read("Bambu Lab P1S 0.2 nozzle - Bambuddy")
        data["printable_height"] = "240"
        with open(edited, "w", encoding="utf-8") as f:
            json.dump(data, f)
        rows = printer_presets.plan(["P1S"], self.presets, printer_presets.presets_on_disk(self.dir), owned, self.URL)
        self.assertEqual([r["state"] for r in rows], ["restart", "update", "update", "update"])
        self.assertEqual(len(printer_presets.update(self.dir, rows, self.URL)), 3)
        self.assertEqual(self.read("Bambu Lab P1S 0.6 nozzle - Bambuddy")["print_host_webui"], self.URL)
        self.assertNotIn("print_host_webui", self.read("Bambu Lab P1S 0.2 nozzle - Bambuddy"))
        # A new address: ours again need an update; the loaded old one needs a restart once rewritten.
        other = "http://192.0.2.7:8000/"
        loaded = self.presets + [{"name": "Bambu Lab P1S 0.4 nozzle - Bambuddy", "is_system": False,
                                  "printer_agent": "bambuddy", "print_host_webui": self.URL}]
        on_disk = printer_presets.presets_on_disk(self.dir)
        self.assertEqual(printer_presets.plan(["P1S"], loaded, on_disk, owned, self.URL)[1]["state"], "ready")
        rows = printer_presets.plan(["P1S"], loaded, on_disk, owned, other)
        self.assertEqual(rows[1]["state"], "update")
        printer_presets.update(self.dir, rows, other)
        on_disk = printer_presets.presets_on_disk(self.dir)
        self.assertEqual(printer_presets.plan(["P1S"], loaded, on_disk, owned, other)[1]["state"], "restart")

    def test_remove_takes_presets_with_any_address(self):
        rows = printer_presets.plan(["P1S"], self.presets, {}, set(), self.URL)
        written = printer_presets.create(self.dir, rows, self.URL)
        removed, kept = printer_presets.remove(self.dir, written)
        self.assertEqual((len(removed), kept), (4, []))

    def test_written_by_plugin(self):
        name = "Bambu Lab P1S 0.4 nozzle - Bambuddy"
        ours = printer_presets.preset_content(name, "Bambu Lab P1S 0.4 nozzle", self.URL)
        self.assertTrue(printer_presets.written_by_plugin(name, ours))
        self.assertFalse(printer_presets.written_by_plugin(name, {**ours, "bbl_use_printhost": "0"}))
        self.assertFalse(printer_presets.written_by_plugin(name, {**ours, "printhost_apikey": "x"}))
        self.assertFalse(printer_presets.written_by_plugin(name, None))


class ClientCallsTest(unittest.TestCase):
    def setUp(self):
        self.server = FakeServer()
        self.client = BambuddyClient(Connection(base_url=self.server.url, api_key="k"))

    def tearDown(self):
        self.server.close()

    def test_thumbnail_only_images_through_the_api(self):
        self.server.route("GET", "/api/v1/library/files/3/plate-thumbnail/2", status=404, body={"detail": "x"})
        self.server.routes[("GET", "/api/v1/library/files/3/thumbnail")] = lambda req: (200, {"Content-Type": "image/png"}, b"\x89PNG\r\n\x1a\n123")
        mime, data = self.client.queue_thumbnail({"library_file_id": 3, "library_file_thumbnail": "http://evil/x.png", "plate_id": 2})
        self.assertEqual(mime, "image/png")
        self.assertEqual([r["path"] for r in self.server.requests][-1], "/api/v1/library/files/3/thumbnail")
        self.server.routes[("GET", "/api/v1/library/files/3/thumbnail")] = lambda req: (200, {}, b"<html>")
        self.assertIsNone(self.client.queue_thumbnail({"library_file_id": 3, "library_file_thumbnail": "t"}))
        self.assertIsNone(self.client.queue_thumbnail({"archive_id": 3}))

    def test_resume_by_model_is_quoted(self):
        self.server.route("POST", "/api/v1/queue/model/A1%20Mini/resume", body={})
        self.client.resume_queue(target_model="A1 Mini")
        self.assertEqual(self.server.requests[-1]["path"], "/api/v1/queue/model/A1%20Mini/resume")

    def test_identity_keeps_only_what_it_needs(self):
        self.server.route("GET", "/api/v1/auth/status", body={"auth_enabled": True})
        self.server.route("GET", "/api/v1/auth/me", body={"id": 3, "email": "a@b", "permissions": ["b", "a", "a"]})
        self.assertEqual(control.identity(self.client), {"id": 3, "permissions": ["a", "b"], "open": False})
        self.server.route("GET", "/api/v1/auth/status", body={"auth_enabled": False})
        self.assertTrue(control.identity(self.client)["open"])


if __name__ == "__main__":
    unittest.main()
