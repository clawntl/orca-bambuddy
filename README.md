# Bambuddy for OrcaSlicer

Send sliced plates from OrcaSlicer straight to your self-hosted [Bambuddy](https://github.com/maziggy/bambuddy)
server, and watch your printers without leaving the slicer.

- **Print, queue or store**: OrcaSlicer's own **Print** and **Send** buttons hand the sliced plate
  (`.gcode.3mf`, with thumbnails, plate and filament data) to Bambuddy. Each time you choose:
  - **Print now**: the job goes to Bambuddy's queue and starts as soon as the printer is free.
  - **Add to queue**: the job waits in Bambuddy until you press Start there.
  - **Store only**: the file goes into the Bambuddy library.
- **Your Bambuddy printers in OrcaSlicer**: they appear in the Device tab and the print dialog,
  with live state, temperatures, progress, layers, AMS slots and the live camera. OrcaSlicer maps
  filaments to AMS slots and warns when the plate was sliced for a different printer model.
- **A Bambuddy tab** in OrcaSlicer's colours with Bambuddy's green, in four pages:
  - **Printers**: a card per printer with state, job, progress, layer, remaining time, the loaded
    filaments (AMS slots and external spool, named after the Bambuddy preset of the slot),
    temperatures, errors, a camera snapshot, **Plate is clear** when Bambuddy waits for it, and the
    smart plug with its power use and an on/off switch. Below, the sends of this session.
  - **Queue**: the active queue with plate pictures; start, cancel, stop, reorder, move a job to
    another printer of its model, resume a held queue. **History** (Bambuddy 1.3) with
    **Print again**.
  - **Send**: send an exported sliced file, with library folder, cost centre and power off.
  - **Setup**: connection, send defaults, the Bambuddy printer presets, the filament export.
- **Bambuddy's own web interface in a Device (Web) tab** next to the Device tab, as OrcaSlicer
  shows Mainsail for a Klipper printer, while one of the plugin's printer presets is selected.
- **Send choices**: library folder, cost centre (when Bambuddy's billing is on) and *switch the
  printer off when done* (printers with a smart plug), in the Print/Send dialog and the Send page.
- **Notifications** when a job is queued, starts, finishes its first layer, or fails.

Works on your LAN or VPN with just a URL and an API key. Bambuddy behind Cloudflare Zero Trust
works too, with a Cloudflare Access service token, and so does any other reverse proxy that accepts
a header (extra HTTP headers).

> OrcaSlicer's plugin system is an alpha feature, and the native Print/Send integration uses its
> experimental *printer agents*. See [Known limitations](#known-limitations).

## How this differs from Bambuddy's Virtual Printer

Bambuddy can already receive jobs from a slicer through its **Virtual Printer**. Bambuddy then
pretends to be a Bambu Lab printer on your network, and the slicer talks to it with the Bambu LAN
protocols. This plugin instead talks to Bambuddy's **web API**, over the same single HTTP(S) port
you open Bambuddy's web page on.

| | Virtual Printer | This plugin |
|---|---|---|
| Network traffic | several raw TCP/TLS services plus UDP discovery (see below) | HTTP(S) to the Bambuddy URL only |
| Through a reverse proxy, Cloudflare Access or a tunnel | no: these are not HTTP, so HTTP proxies cannot carry them; needs a VPN, port forwarding, or Bambuddy's host networking | yes, like the web page; Cloudflare service token or extra headers supported |
| Discovery | SSDP broadcast, so the same LAN only; across a VPN or router you add the IP by hand | none needed: Bambuddy lists the printers |
| What happens to a job | fixed per virtual printer: its mode (archive, review, queue, proxy) | chosen per send: Print now, Add to queue, Store only |
| Target printer | the virtual printer; its settings decide which real printer, if any, gets the job | a real Bambuddy printer, chosen in OrcaSlicer's dialog |
| Printer status in the slicer | the virtual printer's (in proxy mode, the one printer it forwards) | all your Bambuddy printers, live, plus the live camera and snapshots |
| Slicers | Bambu Studio and any OrcaSlicer version, no plugin | OrcaSlicer 2.5+ with this plugin (alpha) |

Ports the Virtual Printer needs, per virtual printer (Bambuddy 1.2.5.7):

| Port | Protocol | Purpose |
|---|---|---|
| 2021 | UDP | SSDP discovery (broadcast) |
| 3000, 3002 | TCP (plain / TLS) | "bind with access code" handshake |
| 8883 | TCP, TLS | MQTT (commands and status) |
| 990 | TCP, TLS | implicit FTPS (file upload) |
| 50000–50100 | TCP | FTP passive data connections |
| 6000, 322 | TCP, TLS | proxy mode only: file transfer tunnel and RTSP camera |

This plugin needs one: Bambuddy's web port (8000 by default, or 443 behind a reverse proxy).
Use the Virtual Printer for Bambu Studio, older OrcaSlicer versions, or a no-plugin setup on the
same LAN. Use this plugin when Bambuddy is only reachable over HTTP(S), for example behind
Cloudflare Zero Trust, a reverse proxy or a tunnel, or when you want to choose the action and the
printer per send.

## Requirements

- OrcaSlicer **2.5.0-alpha**, **2.5.0-beta** or **2.5.0-rc** (Windows, macOS, Linux).
- Bambuddy **1.2.5.7** (tested; 1.3.0b1 was tested too).
- A Bambuddy API key. Nothing else to install: the plugin uses only Python's standard library.

## Install

1. Download `orca_bambuddy_any.whl` from the project's GitHub **Releases** (or the
   *orca-bambuddy-wheel* artifact of a *Build* workflow run, or build it yourself with
   `python3 tools/build_wheel.py`). Once it is on OrcaCloud you can instead sign in to OrcaCloud,
   use **Browse plugins** in the Plugins dialog, subscribe to it there, and skip step 2.
2. In OrcaSlicer open **☰ menu > Plugins**, open the arrow next to **Install plugin**, choose
   **Install local plugin** and pick the `.whl` file.
3. Tick **Activate** next to *orca-bambuddy*, then restart OrcaSlicer.

OrcaSlicer keeps a local install and an OrcaCloud subscription apart, each with its own settings.
When you switch from one to the other, the new one takes over the old one's settings the first
time it starts, and a notification says so. Deactivate or remove the old one afterwards.
4. The first time the plugin starts, OrcaSlicer asks for permissions. Answer **Yes**: the plugin
   does all network and file work in background threads so the slicer never freezes. OrcaSlicer
   remembers the answers until you install a new version.
   - **2.5.0-alpha** asks once: *Plugin "orca-bambuddy" is requesting permission to create a
     thread.*
   - **2.5.0-beta** and **2.5.0-rc** ask once, while the plugin loads, for: creating threads;
     reading OrcaSlicer's temp folder (`<temp>/orcaslicer_<uid>/orcaslicer_model`, where
     OrcaSlicer puts the sliced file for Print/Send) and your export folder (default
     `~/Downloads`); network access to your Bambuddy host and to `http://127.0.0.1` (the
     plugin's local camera relay, see [Watch your printers](#watch-your-printers)); and running
     `xdg-open <your Bambuddy URL>` (`open` on macOS), which the **Open Bambuddy** links use.
     Answering No stops the plugin from loading. The host is known only after you enter the URL,
     so **after setting or changing the Bambuddy URL, restart OrcaSlicer** and answer Yes again.
     Until then the plugin says so instead of connecting.
   - **Open Bambuddy** and *Open in Bambuddy* (in notifications) always open the Bambuddy
     dashboard.

A **Bambuddy** tab now appears next to Prepare, Preview, Device and Project.

## Set up Bambuddy

### Create the API key

In Bambuddy open **Settings > API Keys > Create New API Key**, name it (for example "OrcaSlicer")
and tick only:

| Permission | Why the plugin needs it |
|---|---|
| **Read Status** | list printers, show their status, follow queued jobs, the camera |
| **Manage Queue** | Print now and Add to queue |
| **Manage Library** | upload the sliced file |
| **Control Printer** (optional) | **Plate is clear** and the smart plug switch in the Bambuddy tab |

Leave everything else unticked. Without **Control Printer** those two controls are hidden. You can
also limit the key to some printers. Copy the key: Bambuddy shows it only once. What a key may do
in the queue follows Bambuddy's rules for its owner: reordering and resuming the queue need
permission for every item (an administrator's key), starting, cancelling and moving need it for
the item (your own items, or every item).

If authentication is turned off in Bambuddy, the plugin works without a key. Test connection
will point this out.

### Connect the plugin (LAN or VPN)

1. Open the **Bambuddy** tab and expand **Settings**.
2. **Bambuddy URL**: the address you open Bambuddy at, for example `http://192.168.1.50:8000`.
3. **API key**: paste the key.
4. **Save**, then **Test connection**. It checks, in order: the server is reachable and is
   Bambuddy, the Cloudflare token (if set), the API key, and each permission the plugin needs.
   Any missing permission is named with its Bambuddy label.

### Bambuddy behind Cloudflare Zero Trust (optional)

If Bambuddy is published through Cloudflare Access, the plugin must present a service token:

1. In the Cloudflare Zero Trust dashboard go to **Access > Service Auth > Service Tokens > Create
   Service Token**. Copy the **Client ID** and **Client Secret**.
2. Open **Access > Applications**, edit the application that protects Bambuddy, and add a policy
   with **Action: Service Auth** that **includes** that service token. Keep your existing Allow
   policy for browser logins.
3. In the plugin's settings tick **Cloudflare Access** and enter the Client ID and Client Secret.

The plugin then sends `CF-Access-Client-Id` and `CF-Access-Client-Secret` with every request. When
**Cloudflare Access** is off, these headers are never sent. Cloudflare's free plan rejects uploads
larger than **100 MB**, so behind Cloudflare the plugin refuses larger files up front with a clear
message. Raise **Upload limit (MB)** if your plan allows more.

### Other reverse proxies: extra HTTP headers (optional)

If Bambuddy sits behind another proxy that lets clients through with a header (an API token in
Authentik or Authelia, a shared secret checked by nginx, Caddy or Traefik, HTTP basic auth, ...),
enter it under **Extra HTTP headers**, one per line:

```
X-Proxy-Token: 0123456789abcdef
Authorization: Basic dXNlcjpwYXNzd29yZA==
```

- The headers are sent with every request, and to nothing but your Bambuddy URL.
- Values are treated like the API key: they are not shown again after saving (only the header
  names are), and they never appear in logs or notifications. Leave the field empty to keep the
  saved headers, type new lines to replace all of them, or tick **Forget the saved extra
  headers**.
- The plugin authenticates to Bambuddy with `X-API-Key`, so the standard `Authorization` header is
  free for the proxy.
- Headers the plugin sets itself cannot be replaced: `X-API-Key`, `Accept`, `Content-Type`,
  `Content-Length`, `Transfer-Encoding`, `Host`, `Connection`, and the two `CF-Access-*` headers
  (use the Cloudflare option for those). A malformed or reserved line is refused when you save in
  the Bambuddy tab; one saved through the Plugins dialog is skipped and reported by **Test
  connection**.
- **Test connection** lists the header names it sends.

### HTTPS with a self-signed certificate

Either enter the certificate (PEM) in **CA file**, or untick **Verify the server certificate**.

### All settings

| Setting | Default | Meaning |
|---|---|---|
| Bambuddy URL | empty | required |
| API key | empty | required unless Bambuddy has authentication off |
| Cloudflare Access, Client ID, Client secret | off | see above |
| Extra HTTP headers | empty | `Name: value` per line, for other reverse proxies; secret |
| Default action | Print now | preselected choice; the Send button never preselects Print now |
| Ask on every send | on | show the Print now / Add to queue / Store only choice each time |
| Printer choice | preselect best match | for *Send a sliced file*: preselect, or always choose yourself |
| Remember printer | on | remember the printer per printer preset (*Send a sliced file*) |
| Identical file in library | reuse | do not upload a file Bambuddy already has from this plugin |
| Export folder | `~/Downloads` | where *Send a sliced file* looks for exports |
| Verify the server certificate / CA file | on / empty | HTTPS checks |
| Timeout (s) | 15 | per request; uploads allow 120 s between chunks |
| Upload limit (MB) | 0 | 0 = no limit, or 100 MB when Cloudflare is in front |
| Status refresh (s) | 5 | how often the Bambuddy tab refreshes while it is visible |
| Library folder | top level | where uploads go (Setup > Send defaults) |
| Cost centre | none | preselected when Bambuddy's billing is on; without one, the plugin asks |
| Power | off | preselect *switch the printer off when done* for printers with a smart plug |

The same settings are in **Plugins > orca-bambuddy > Config** (select *Bambuddy printer agent*).

## Print with OrcaSlicer's Print and Send buttons

This uses OrcaSlicer's experimental printer agents. Set it up once:

1. **Preferences > Developer**: tick **Use printer agents instead of print hosts**.
2. Select your Bambu Lab printer preset, open its settings (pencil icon), switch to **Advanced**
   mode, and in **Basic information > Advanced** set **Printer Agent** to **Bambuddy**. Save the
   preset; OrcaSlicer saves it as a user preset. Use one such preset per printer model you own.
   Leave the preset's **print host** (physical printer / connection) empty: the plugin's own
   settings say where Bambuddy is. With a print host set, OrcaSlicer connects to that address
   instead of a Bambuddy printer, and the plugin says so.
3. Restart OrcaSlicer, or select another preset and then this one again.
4. In the **Device** tab, open the printer list: your Bambuddy printers are listed. Select one.
   The first time, OrcaSlicer asks for an **access code**. The plugin does not use it, so type
   anything, for example `bambuddy`. OrcaSlicer remembers it for that printer. OrcaSlicer
   2.5.0-rc also remembers the printer you selected, and connects to it again when you open the
   Device tab.

**Why your printers are listed again.** OrcaSlicer keeps a separate printer list, with its own
access codes, for each printer agent. While a Bambuddy preset is selected, the Device tab shows
the printers Bambuddy reports, as new entries (each needs the access code once). Your printers
from Bambu Lab's own connection are not lost: they come back when you select a preset without
the Bambuddy agent.

**OrcaSlicer 2.5.0-alpha at startup.** The alpha sometimes selects the printer preset before the
plugin has loaded, and then does not start the Bambuddy agent. The plugin shows a notification
when that happened; select another printer preset and then the Bambuddy one again.

Then:

1. Slice, and press **Print plate**. OrcaSlicer's print dialog shows the selected Bambuddy printer
   (2.5.0-rc adds your Bambuddy address to each name, for example *X1C (bambuddy.example.com)*),
   maps your filaments to its AMS slots, and offers its usual options (timelapse, bed levelling,
   flow calibration). If the plate was sliced for a different model, OrcaSlicer warns you, and the
   plugin also refuses a model Bambuddy cannot run.
2. Press **Send**. The plugin asks what to do, with **Print now** preselected. Tick **Don't ask
   again** to always use your choice.
3. The upload progress shows in OrcaSlicer's dialog, followed by a notification with an **Open in
   Bambuddy** link.

The **Send** entry of the Print button's menu ("send to printer storage") works the same way, with
**Add to queue** preselected.

The same dialog offers the **library folder**, the **cost centre** when Bambuddy's billing is on,
and **Switch the printer off when the print is done** when Bambuddy has a smart plug for the
printer. With *Don't ask again* these choices become the defaults (Setup > Send defaults). With
billing on and no default cost centre, the dialog is shown anyway: Bambuddy refuses a print
without one.

### Bambuddy presets for every nozzle size, with Device (Web)

OrcaSlicer's nozzle size switch (next to the printer preset) looks for a preset named like the
current one with the new size. From a single hand-made Bambuddy preset it falls back to the system
preset of the new size, which has no Bambuddy agent. In the Bambuddy tab, **Setup > OrcaSlicer's
Print and Send buttons > Create or update presets** writes one user preset per nozzle size for the
models of your Bambuddy printers, for example *Bambu Lab P1S 0.4 nozzle - Bambuddy* and *Bambu Lab
P1S 0.6 nozzle - Bambuddy*. Each inherits the system preset and sets only the Printer Agent and the
printer's web interface.

That web interface adds a **Device (Web)** tab next to the Device tab, with Bambuddy itself in
OrcaSlicer's plain web view, the one a Klipper printer shows Mainsail in: Bambuddy looks as in a
browser (sign in there once; it remembers you). The presets turn on *Use 3rd-party print host* and
set Bambuddy's address as the device UI, which is what makes OrcaSlicer show that tab for a Bambu
printer; the print host address and its API key stay empty, so Print and Send still go through the
Bambuddy agent, and the Device tab, the AMS and filament sync work as before.

OrcaSlicer loads the presets at its next start; then select one of them. Presets the plugin wrote
earlier, or for another Bambuddy address, show **Update**; the same button rewrites them. **Remove
the plugin's presets** deletes the ones the plugin wrote, except those you changed since (a preset
you save in OrcaSlicer counts as changed and is never touched).

Print options from OrcaSlicer's dialog (bed levelling, flow and vibration calibration, timelapse,
layer inspection, AMS mapping) are passed to Bambuddy's queue. When the printer is offline or busy,
OrcaSlicer cannot see its AMS, so Bambuddy maps the filaments when it starts the job.

## Watch your printers

- **Device tab**: the selected Bambuddy printer, live (state, progress, layer, remaining time,
  temperatures, AMS, external spool and the slot in use), refreshed every 3 seconds. Two-nozzle
  printers (H2D, H2D Pro, H2C) show both nozzles, the active one, and which AMS feeds which
  nozzle, and OrcaSlicer's print dialog maps filaments per nozzle. The sync button of the
  filament list picks the matching OrcaSlicer presets for the spools set in Bambuddy (for
  example SUNLU PLA Matte), as with a directly connected Bambu printer. When Bambuddy does not answer,
  the tab keeps the last known status for 30 seconds, then shows the printer offline and the
  plugin tells you why; it recovers by itself.
- **Camera in the Device tab**: press play under the camera view. The picture is Bambuddy's live
  camera stream (10 frames per second), so it works wherever Bambuddy is reachable, including
  behind Cloudflare Access or a proxy. OrcaSlicer plays it with its own video player, which
  cannot send the API key or proxy headers, so the plugin hands it a local address
  (`http://127.0.0.1:<random port>/...`, reachable only from this computer) and forwards the
  stream from Bambuddy. When the camera fails, OrcaSlicer shows *Video Stopped* and the plugin
  posts one notification with the reason. Stopping the video ends the stream in Bambuddy too.
- **Bambuddy tab, Printers**: all printers as cards. Click one for a camera snapshot (**Refresh
  camera** for a new one, click the picture to enlarge it). The tab polls only while it is
  visible.
- **Device (Web) tab**: Bambuddy itself, next to the Device tab, while one of the plugin's
  presets is selected (see [Bambuddy presets for every nozzle
  size](#bambuddy-presets-for-every-nozzle-size-with-device-web)).
  OrcaSlicer restyles any page a plugin's own tab opens (its buttons, colours and a smaller
  font), which is why Bambuddy is shown there and not in a tab of the plugin.

## The print queue

The **Queue** page of the Bambuddy tab shows what is printing and what waits, in Bambuddy's order,
with the plate picture, printer, time, filament and who queued it. Depending on the API key:

- **Start** a job that waits for a manual start; **Cancel** a waiting job; **Stop print** a running
  one. Cancel and Stop ask for a second click.
- **Move up / down** (administrator keys): saved only if the queue did not change meanwhile.
  Copies of a batch stay together.
- **Move to...** another printer of the model the plate was sliced for, or to *any* printer of
  that model. The slot mapping is cleared and the job waits for a manual start, so nothing starts
  unseen on another printer.
- **Resume queue** for jobs held by *only if the previous print succeeded*.
- **History** (Bambuddy 1.3 and later): finished, failed, skipped and cancelled jobs.
  **Print again** queues a failed or cancelled job anew with its options, waiting for a manual
  start.
- **Notifications** after a send: *queued* (or *waiting for a manual start*), *started printing*,
  *first layer finished*, and errors (failed or cancelled job, printer HMS errors). The plugin
  follows each job for up to 24 hours while OrcaSlicer is open.

## Filament presets: keep Bambuddy and OrcaSlicer in sync

OrcaSlicer's **Sync filaments** (the sync button of the filament list) picks a preset for each
AMS slot by the slot's filament id. The id comes from the preset the slot is set to in Bambuddy.
When OrcaSlicer has no preset with that id, the slot comes in as a Generic filament.

| Slot set in Bambuddy to | OrcaSlicer selects |
|---|---|
| A built-in preset (Bambu's catalogue: Bambu, Generic, SUNLU, PolyTerra, PolyLite, eSUN PLA+, Overture and others) | the matching system preset |
| A filament of OrcaSlicer's library (Elegoo, FilAr, COEX, addnorth and others) exported by the plugin and imported in Bambuddy | that library preset |
| An OrcaCloud copy of a library filament ("Save as", e.g. *Elegoo PLA Basic @P1S*), set with *Configure AMS Slot* | the library preset it was copied from |
| A preset of your own made in OrcaSlicer as a **new** filament and synced through OrcaCloud | that preset |
| A Bambu Studio preset from Bambu Cloud | that preset, once you import it into OrcaSlicer (*File > Import > Import Configs*) |

Bambuddy does not always put the preset's own id into the slot. *Configure AMS Slot* gives an
imported preset, or an OrcaCloud copy made with "Save as", a generic id, and a K profile
calibrated with another filament replaces the slot's id with that filament's (the printer stores
calibrations by filament). For a slot set to a library filament with *Configure AMS Slot*, the
plugin reads which preset Bambuddy recorded for the slot and reports that filament to OrcaSlicer
instead, as long as the printer still reports the id Bambuddy sent with it. The printer keeps its
id and K profile.

These still come in as Generic:

- **A "Save as" copy whose name is not a library filament plus the printer part.** OrcaSlicer
  never selects a preset that inherits from another. Use the library filament itself (export
  below), or create a new filament.
- **A built-in or Bambu Cloud preset with a K profile of another filament**: OrcaSlicer selects
  the K profile's filament, or Generic when it has no preset for it. Pick a K profile of the same
  filament, or none.

### Export the filaments you use to Bambuddy

1. In OrcaSlicer, select the printer preset of your Bambuddy printer and tick the filaments you
   use in OrcaSlicer's filament selection.
2. In the **Bambuddy** tab open **Filaments for Bambuddy** and press **Export ticked filaments**.
   The plugin writes `bambuddy-filaments.zip` to its storage folder (see
   [Where settings and secrets are stored](#where-settings-and-secrets-are-stored)); **Show in
   folder** opens it.
3. In Bambuddy, open **Profiles > Local > Import** and choose that file.
4. Set the AMS slots to these presets with *Configure AMS Slot*, or give your spools these presets
   and assign the spools to the slots.

The file holds one preset per filament: the printer-independent version (`@System`) where
OrcaSlicer has one, named without the printer part (*Elegoo PLA Basic*), with all settings
resolved and the filament id of OrcaSlicer's library. Filaments Bambuddy already has built in are
left out. A filament this plugin version does not know (OrcaSlicer added it later) is listed as
not exported. Bambuddy skips names it already has, so after ticking more filaments, export and
import again; to replace a preset, delete it in Bambuddy first.

The import needs a Bambuddy login with the *Settings* permission. Bambuddy does not let API keys
change presets, which is why the plugin writes a file instead of uploading it.

## Without printer agents: Send a sliced file

If you prefer not to enable the experimental printer agents:

1. Slice and use **File > Export > Export plate sliced file** (or **Export all plates sliced
   file**) into your export folder (default `~/Downloads`).
2. In the **Bambuddy** tab open **Send**, pick the export, or enter its path, and press **Load**.
3. The plugin reads which printer the file was sliced for and preselects the best Bambuddy
   printer: the one you used last with this printer preset, else the only matching printer, else
   an idle one. If several printers of that model are busy, it offers **Any X1C (first free)**,
   which uses Bambuddy's "any printer of this model" targeting. A printer of the wrong model is
   blocked; an offline one gives a warning.
4. Choose the action, and for files with several plates either one plate or **All plates** (one
   queue item per plate). Where Bambuddy has them, choose the library folder, the cost centre and
   whether to switch the printer off when done. Press **Send to Bambuddy**.

## Troubleshooting

| Message | What to do |
|---|---|
| Connection to *host* refused / host name could not be resolved | wrong address or port, or Bambuddy is not running |
| *host* answered, but not with the Bambuddy API / No Bambuddy API found | the URL points to something else; use the address you open Bambuddy at, without `/api/v1` |
| The server redirected to … | use the final address (often `https://`) |
| The API key was rejected | create a new key in Bambuddy |
| The key lacks 'Manage Library' (can_manage_library) … | create a key with that permission |
| Cloudflare Access returned its login page … | Bambuddy is behind Cloudflare Access: set up the service token |
| Cloudflare Access rejected the service token | check the ID and secret, and the *Service Auth* policy |
| A proxy in front of Bambuddy refused the request (HTTP 401/403/407) | the proxy wants a header: add it under **Extra HTTP headers**, or check the one you entered |
| The server redirected to … (a login page) | a proxy's login page: add the header it expects, or use the final address as the URL |
| Extra header … is set by the plugin itself / is not 'Name: value' | fix that line |
| … is N MB; the upload limit is 100 MB | Cloudflare free plan limit, see above |
| The TLS certificate of *host* is not trusted | set **CA file** or turn off certificate verification |
| *printer* is offline | the job waits in Bambuddy's queue until the printer is back |
| This plate was sliced for X1C, but *printer* is a A1 Mini | select the matching printer preset and slice again |
| The plugin is not allowed to start its background threads | you answered No to the thread prompt: reinstall the plugin, or restart and answer Yes |
| OrcaSlicer has not allowed the plugin to connect to *host* yet / did not allow the plugin to connect | OrcaSlicer 2.5.0-beta and later: restart OrcaSlicer after setting the URL, and answer Yes to the network prompt |
| Device tab says "Connecting..." or "Failed to connect to the printer" | the plugin got no status from Bambuddy. A notification *no status of printer for 30 s* gives the reason; check that Bambuddy is reachable |
| This printer preset has a print host set … | clear the print host of the printer preset, then select the printer from the Bambuddy list in the Device tab |
| OrcaSlicer selected this printer preset before the Bambuddy printer agent was ready … | OrcaSlicer 2.5.0-alpha: select another printer preset and then the Bambuddy one again |
| Bambuddy no longer has this printer | the printer was deleted or deactivated in Bambuddy; select another one |
| Sync: *… is connected, but no filament system … was found on it* | Bambuddy has no AMS data for the printer. An offline printer keeps its last AMS in Bambuddy only until Bambuddy restarts: switch the printer on, wait until Bambuddy shows it online, and sync again |
| *Your connection isn't private* (`NET::ERR_CERT_AUTHORITY_INVALID`) in Device (Web) | Bambuddy's HTTPS certificate comes from your own certificate authority. The plugin trusts it through **CA file** (or with certificate checks off), but OrcaSlicer's web views use the operating system's store. Import the CA certificate into Windows' *Trusted Root Certification Authorities* (Current User), or the macOS keychain, and restart OrcaSlicer |
| The plugin may not read *file* … audit permission required | OrcaSlicer 2.5.0-beta or later refused a file read. For Print/Send, update the plugin and restart. For a file picked in the Bambuddy tab outside the export folder, answer Yes to OrcaSlicer's prompt and send again |

The plugin logs to OrcaSlicer's Python log, `<data dir>/log/python_*.log`, with lines starting
with `[bambuddy]`. Secrets are never logged or shown in notifications.

## Where settings and secrets are stored

OrcaSlicer's data directory (`<data dir>`) is `%APPDATA%\OrcaSlicer` on Windows,
`~/Library/Application Support/OrcaSlicer` on macOS, and `~/.config/OrcaSlicer` on Linux.

| What | Where |
|---|---|
| Settings, **including the API key, Cloudflare secret and extra headers, in plain text** | `<data dir>/orca_plugins/config.json` (OrcaSlicer's plugin configuration store) |
| Printer remembered per preset, hashes of uploaded files | `<data dir>/orca_plugins/plugin_data/<plugin key>/state.json` (OrcaCloud: `plugin_data/_subscribed/<user>/<plugin key>/state.json`) |
| The access code you typed per printer | OrcaSlicer's own `OrcaSlicer.conf` |
| Permissions granted to the plugin | `<data dir>/orca_plugins/<plugin folder>/.install_state.json` |
| A copy of the Bambuddy URL and export folder, for the permission request at load (fallback) | `<data dir>/orca_plugins/plugin_data/<plugin key>/state.json` |
| Filaments exported for Bambuddy | `<data dir>/orca_plugins/plugin_data/<plugin key>/bambuddy-filaments.zip` |

OrcaSlicer 2.5 offers plugins no encrypted secret store. Anyone who can read your OrcaSlicer data
directory can read the API key, so give the key only the three permissions above. The settings
pages never show a saved secret again: leave the field empty to keep it, or tick **Forget the
saved API key**.

## Known limitations

- **Experimental OrcaSlicer features.** The plugin system is alpha and printer agents sit behind a
  developer preference. A future OrcaSlicer release may change the API; everything that touches it
  is in one file (`orca_adapter.py`).
- **Access code prompt.** OrcaSlicer asks for an access code the first time each printer is
  selected. Any value works.
- **No printer control in the Device tab.** Pause, resume, stop, temperatures, fans and AMS
  actions from the Device tab are reported as not supported (phase 2). The Bambuddy tab can stop a
  queued print, confirm a cleared plate and switch a smart plug.
- **Camera settings**: the buttons above the Device tab camera (recording, timelapse, resolution)
  send printer commands, which the plugin answers as not supported, like the other controls.
- **"Any printer of this model"** is only available in *Send a sliced file*. OrcaSlicer's print
  dialog always targets one printer.
- **The plugin cannot export a plate by itself.** OrcaSlicer 2.5's plugin API cannot trigger the
  sliced-file export. That is why printing goes through OrcaSlicer's Print button (printer agents)
  or through an exported file.
- **Job tracking** runs only while OrcaSlicer is open, and for up to 24 hours per job.
- **"Print all plates"** from OrcaSlicer's dialog should queue one item per plate, but it was not
  tested.
- **H2C nozzle rack**: an H2C shows as a printer with two nozzles; the rack is not shown.
- **Generated printer presets** are loaded at OrcaSlicer's next start; OrcaSlicer's plugin API
  cannot reload user presets. The plugin finds the preset folder from your own presets; with none
  saved yet and an account signed in, save any preset once.
- **Queue history** needs Bambuddy 1.3; *Resume queue* for jobs sent to *any printer of a model*
  too. On 1.2.5.7 the rest of the queue page works.
- **Filament export**: the plugin knows the filament ids of OrcaSlicer's library as of the version
  it was built from (OrcaSlicer's plugin API does not expose them, and OrcaSlicer 2.5.3 installs
  its profiles packed). Filaments added to the library later are listed as not exported.

## Phase 2 roadmap

| Feature | Where it plugs in |
|---|---|
| Push updates via Bambuddy's WebSocket (`/api/v1/ws`) instead of polling | `Service._run` polling loop, `refresh_status`, `agent_push_status` |
| Print controls: pause, resume, stop | `Service.agent_command` (Bambu JSON → `POST /printers/{id}/print/pause` etc.; needs **Control Printer**) |
| HMS errors in the Device tab | `bambu_dialect.push_status` (`hms` list) |
| Fuller device emulation | `bambu_dialect.push_status` (more fields), `agent_command` |

## Development

```
python3 -m unittest discover -s tests                       # 211 tests; no OrcaSlicer, no printers
BAMBUDDY_TEST_URL=http://127.0.0.1:8000 BAMBUDDY_TEST_KEY=bb_... \
  python3 -m unittest discover -s tests -p 'test_live*'      # against a real Bambuddy
python3 tools/build_wheel.py                                # writes dist/*.whl (standard library only)
python3 tools/update_filament_ids.py v2.5.3                 # regenerate filament_ids.py
python3 tools/update_filament_library.py <OrcaSlicer checkout>  # regenerate filament_library.py
```

CI: `.github/workflows/build.yml` runs the unit tests on Python 3.10 to 3.13 and builds the
wheel on every branch push and pull request (downloadable as the *orca-bambuddy-wheel*
artifact). A newer push to the same branch cancels the run still in progress. In a fork, turn on
Actions once in the fork's **Actions** tab: GitHub runs no workflows of a fork until then.

The wheel is always named `orca_bambuddy_any.whl`, without a version. OrcaSlicer keys a locally
installed plugin by its file name, and that key labels the saved settings, the plugin's storage
folder, the thread permission and the plugin references in printer presets. A versioned name
would lose all of them on every update. `_any` is the target-OS suffix OrcaCloud requires.

### Releasing and publishing to OrcaCloud

OrcaCloud (cloud.orcaslicer.com) is OrcaSlicer's plugin registry: plugins listed in its **Plugin
Hub** can be found with **Browse plugins** in OrcaSlicer, subscribed to, and updated from the
Plugins dialog. Plugins are a Beta feature there.

One-time setup:

1. Sign in at <https://cloud.orcaslicer.com>, open **Plugins > Shared Plugins** and click **+**.
2. Upload `dist/orca_bambuddy_any.whl`, add `assets/listing.png` as the plugin image (1024×1024;
   OrcaSlicer also shows it as the thumbnail in its Plugins dialog), check the name, and write the
   description (the README's first sections work well). The image is rendered from
   `assets/listing.svg`: `inkscape assets/listing.svg -o assets/listing.png -w 1024 -h 1024`.
3. Set the **Version** (`X.Y.Z`, no suffixes), the **Type**, and **Compatible OrcaSlicer
   Version** (2.5.0-alpha or later). Add a changelog and tags (for example `bambuddy, bambu lab,
   printer, queue`), tick **Public Plugin**, and click **Create plugin**.
4. To publish later versions from GitHub: in the plugin's **Edit plugin** dialog, under **GitHub
   publishing**, connect this repository (`owner/repository`). Then set the repository variable
   `ORCACLOUD_PUBLISH` to `true` (GitHub: Settings > Secrets and variables > Actions >
   Variables). No secrets are needed: the workflow authenticates with GitHub's OIDC token.

Each release, the simplest way: **Actions > Release > Run workflow** on GitHub, on the default
branch. Pick the version step from the last release tag:

| Step | From v0.5.2 |
|---|---|
| patch (default) | v0.5.3 |
| minor | v0.6.0 |
| major | v1.0.0 |
| current | `__version__` as it is, for a version you already set by hand |

The run writes the version to `__version__` in `src/orca_bambuddy/orca_adapter.py`, commits
*Release X.Y.Z* to the branch, and releases that commit. Type release notes in the form, or
leave the field empty for notes generated from the pull requests and commits since the last
release. It stops without changing anything when the version is already released, when the step
would go below a `__version__` you set by hand (pick *current* then), or when the branch got new
commits during the run.

The other ways need `__version__` bumped and pushed first (higher than the version on OrcaCloud):

- Push the tag: `git tag v0.6.0 && git push origin v0.6.0`. The release gets generated notes.
- Publish the release yourself, with your own notes, in the GitHub UI or with
  `gh release create v0.6.0 --notes "..."`.

Each version is released once, whichever way. `.github/workflows/release.yml` runs the tests, checks the tag against `__version__`, creates
the release unless you published it, attaches `orca_bambuddy_any.whl` to it, and, with
`ORCACLOUD_PUBLISH` set, uploads it to OrcaCloud as the new version. The release notes become
the OrcaCloud changelog. A tag that does not match `__version__` fails before anything is
created.

Without the GitHub connection, update the listing by hand: **Edit plugin**, replace the file,
bump the version, add the changelog.

Author: Jan Gnip.

Layout: `bambuddy.py` (REST client), `matching.py`, `sliced3mf.py`, `bambu_dialect.py` (Bambuddy →
Bambu device JSON), `service.py` (threads, sends, polling, agent logic), `control.py` (queue, plate
and power controls), `printer_presets.py` (the "- Bambuddy" printer presets), `ui.py` (pages), and
`orca_adapter.py` (the only module that imports OrcaSlicer's `orca` API). See [NOTES.md](NOTES.md)
for the research behind it.

## Credits

The queue controls, the plate and smart plug controls, the cost centres, power off after the
print and the per-nozzle printer presets were ported from **BamDock** (an MIT-licensed fork of
this plugin, by "BamDock contributors") and reworked for this plugin. See [NOTICE](NOTICE).
