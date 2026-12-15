# Track Mirror — Canonical Project State

Last updated: 2026-11-19

## Core concept

Track Mirror is a Spotify companion application that mirrors track identity and playback state between listeners. It does not rebroadcast or proxy Spotify audio. Each listener's own Spotify client performs playback.

## Current product direction

- Follow a selected friend's listening activity closely enough that the follower's own Spotify client can play the corresponding tracks.
- Prefer the term **mirroring** rather than rebroadcasting.
- Move away from OCR/screen scraping where practical.
- Preserve the existing Spicetify implementation as a **working proof of concept and temporary usable Linux version** while the new Linux Rust/Tauri implementation is developed. Spicetify is not the permanent Linux architecture.
- Use the proven Spicetify Listening Activity/URI work as a reference/source adapter where useful without making the replacement Linux product depend permanently on Spicetify.
- Keep implementation compatible with Spotify platform rules and third-party licenses.
- Distribute Track Mirror and its integration logic, not patched Spotify binaries.
- Treat complete rollback/recovery as a core product requirement.
- Keep the architecture portable across Linux, Windows 11, macOS, Android, and iOS/iPadOS.
- Use **Rust as the canonical portable core** for Track Mirror protocol/state/synchronization/mirroring decisions.
- Use **Tauri 2 as an initial replaceable cross-platform shell**, not as the home of product logic.
- Keep Kotlin, Swift, Spicetify/JavaScript, and desktop-native code as thin platform adapters around the Rust core.
- Android and iOS/iPadOS are the current first device-validation targets, while Linux, Windows, and macOS remain first-class architectural targets.
- Prioritize the lightweight phone remote-control path ahead of the full Android application: the desktop/server remains authoritative, while the phone selects the active follow target or stops following.
- Across every build, Track Mirror controls must **not permanently obscure Spotify/app content**. Prefer normal app chrome for compact status/control, an on-demand modal/popover/sheet for quick controls, and a dedicated Track Mirror screen/window for expanded configuration and diagnostics.
- Across every build, the normal primary control/app surface must visibly identify itself as **Track Mirror** without requiring hover or a prior click.
- The approved primary-control state cue is **▷ Track Mirror** for mirroring OFF and **⇄ Track Mirror** for mirroring ON, or the closest unambiguous native equivalent where exact glyphs are unsuitable.
- The state glyph/icon and **Track Mirror** label must form one actual clickable/tappable control. The state cue must be visually prominent enough to read as intentional interactive UI; the tested Linux reference uses an approximately 26 px state glyph beside compact control text.
- Across phone, tablet, and desktop builds, ordinary quick-control changes must take effect immediately and the quick-control surface must **dismiss itself after the user's completed action**. An X/close affordance may exist as a fallback but must not be required to finish normal source selection or Mirroring ON/OFF changes.
- Closing or dismissing quick controls must never be treated as turning Track Mirror off; mirroring state changes only through an explicit **Mirroring ON / Mirroring OFF** control.
- The approved Spicetify control shown, tested, corrected, and accepted on October 23, 2026 is the current visual/interaction reference to carry forward across platforms where native conventions permit.

See `docs/PRODUCT_REQUIREMENTS.md` for mandatory cross-platform product requirements and `docs/UI_REFERENCE.md` for the approved visual/interaction reference.

## Existing proof of concept

The earliest local Linux proof of concept used `~/.local/bin/follow-amanda` to watch Spotify Friend Activity with desktop automation plus OCR. That established that the core follow/mirror experience is useful, but OCR is transitional rather than the target architecture.

The later Spicetify implementation became the first working non-OCR end-to-end proof of concept and is currently retained as the temporary usable Linux version while the replacement Linux Rust/Tauri build is developed.

## Validated desktop implementation

The current Spicetify-based non-OCR path is working end to end as the legacy proof of concept.

### Listening Activity discovery

`spicetify/track-mirror-friend-activity.js`

This extension runs inside Spotify through Spicetify, detects the rendered **Listening activity** panel, identifies visible friends, extracts visible track/artist text, emits `track-mirror:friend-activity` events, and stores the latest observations in local storage.

### Exact track-URI discovery

`spicetify/track-mirror-dom-uri-probe.js`

This extension probes only the local DOM around already identified Listening Activity rows and recovers exact embedded Spotify track URIs (`spotify:track:...`). This avoids OCR and avoids repeated Spotify catalog-search requests.

### Playback mirroring

`spicetify/track-mirror-playback.js`

This extension provides a user-controlled friend selector plus mirroring ON/OFF control. Enabling mirroring treats the selected friend's currently displayed URI as a baseline, so Track Mirror does not immediately play potentially stale activity. When that selected friend's URI changes, the extension instructs the follower's own Spotify client to play the newly observed exact URI.

The legacy proof-of-concept controls no longer use a permanent floating overlay. The approved Spicetify top-bar control is one actual clickable element that shows **▷ Track Mirror** when mirroring is OFF and **⇄ Track Mirror** when mirroring is ON. The state glyph is deliberately prominent (approximately 26 px in the tested implementation) while the `Track Mirror` text remains compact and readable. Clicking the control opens a React-backed modal containing friend selection, a large explicit **Mirroring ON / Mirroring OFF** control, and status. Friend selection and ON/OFF changes take effect immediately; completed interactions automatically dismiss the quick-control modal, while simply closing the modal never changes mirroring state. This implementation is the current approved visual/interaction reference for future platform builds.

### First successful live end-to-end test

On October 22, 2026, the repository owner confirmed the first successful live mirroring event:

1. Amanda's Listening Activity changed to a new track.
2. Track Mirror detected the changed activity row.
3. Track Mirror recovered the exact embedded Spotify track URI from the local client DOM.
4. The armed playback layer detected the URI change.
5. The user's own Spotify client switched to the mirrored track successfully.

This validated the core product behavior without copying, proxying, or rebroadcasting audio.

A Spotify catalog-search resolver was also explored but encountered HTTP 429 rate-limit responses. The successful current path therefore prefers exact track identifiers already present in source/client state rather than catalog search.

## Priority phone remote-control MVP

On October 24, 2026, the repository owner prioritized a lightweight Android/phone remote controller ahead of the full Android application. The desktop remains the authoritative Track Mirror host; the phone is a thin control surface that can switch the active followed friend or stop following entirely.

The first implementation is intentionally attached to the working Spicetify proof of concept so it can become usable immediately rather than waiting for the full native mobile stack. The current flow is:

```text
phone browser
  -> Track Mirror LAN control server
  -> loopback command bridge
  -> Spicetify TrackMirrorPlayback
  -> selected friend / mirroring ON-OFF
```

The reverse path reports the currently visible Listening Activity friend list, selected friend, and mirroring state back to the phone. LAN control uses a generated pairing token; the Spicetify bridge endpoints remain loopback-only. No Spotify audio is carried by this bridge.

Primary implementation files:

- `scripts/track-mirror-remote-server.py`
- `remote/index.html`
- `spicetify/track-mirror-remote-bridge.js`
- `scripts/track-mirror-remote-info.sh`
- `docs/REMOTE_CONTROL_MVP.md`

The Track Mirror desktop launcher starts the remote server automatically once the updated launcher is installed. This bridge is transitional: its product semantics should later move behind the canonical Rust/Tauri host transport rather than becoming permanent Spicetify-specific product logic.

## Rust-first shared core

The canonical portable implementation now begins with a Cargo workspace containing:

- `crates/track-mirror-core` — framework-independent Rust state and decision engine;
- `plugins/spotify-playback` — thin Tauri/native playback bridge;
- `src-tauri` — thin cross-platform application shell/command bridge;
- `ui` — deliberately small shared UI used to exercise the Rust engine and adapters.

`track-mirror-core` currently owns:

- protocol version and normalized `MirrorEvent` validation;
- selected-listener state;
- armed/disarmed state;
- baseline-on-arm behavior;
- duplicate and out-of-order suppression;
- listener filtering;
- explicit `MirrorAction` decisions for ignore/baseline/play/pause.

The first Rust core test suite has passed in GitHub Actions.

The replacement Linux build is intended to use this same Rust-core / replaceable-adapter architecture as Windows, macOS, Android, and iOS rather than making the legacy Spicetify proof of concept the permanent Linux architecture.

## Rust-to-native mobile playback bridge

The current mobile bridge flow is:

```text
MirrorEvent
  -> Rust MirrorEngine
  -> MirrorAction
  -> Tauri Rust plugin boundary
  -> Kotlin (Android) or Swift (iOS)
  -> follower's Spotify app
```

Only actionable Rust decisions cross the native boundary:

- `Ignored` — no native Spotify call;
- `Baseline` — no native Spotify call;
- `PlayTrack { track_uri }` — native adapter plays the exact Spotify track URI;
- `Pause` — native adapter pauses Spotify.

The native adapters do not implement Track Mirror's baseline, duplicate-suppression, source-selection, or ordering rules. Those remain centralized in Rust.

### Android plugin

Primary files:

- `plugins/spotify-playback/android/src/main/java/com/trackmirror/spotify/SpotifyPlaybackPlugin.kt`
- `plugins/spotify-playback/android/build.gradle.kts`
- `scripts/fetch-spotify-android-app-remote.sh`

The Android plugin uses Spotify Android App Remote 0.8.0, connects/authorizes when necessary, validates exact `spotify:track:` URIs, and translates Rust play/pause requests into Spotify App Remote commands.

Spotify's AAR is **not committed** into Track Mirror. The fetch script downloads the official third-party binary into `plugins/spotify-playback/android/libs/`, and `.gitignore` excludes `*.aar` there.

### iOS/iPadOS plugin

Primary files:

- `plugins/spotify-playback/ios/Package.swift`
- `plugins/spotify-playback/ios/Sources/SpotifyPlaybackPlugin.swift`

The Swift adapter uses Spotify iOS App Remote (currently pinned in the package to 5.0.1). When Spotify is already connected, it sends the exact URI through the player API. When Spotify must be awakened/authorized, it uses Spotify's authorization/play mechanism for the same exact mirrored URI and waits for the return callback rather than issuing a duplicate play.

Track Mirror registers the custom callback scheme:

`trackmirror://spotify-callback`

The Tauri deep-link layer routes that callback to the Swift Spotify adapter. The Rust core has no knowledge of Apple application-switch mechanics.

### Shared development UI

The shared `ui/` now supports:

- Spotify client-ID configuration for mobile development;
- the fixed Track Mirror redirect URI;
- connect/disconnect;
- listener selection;
- arm/disarm;
- manually injecting a normalized mirror event through `process_and_apply_mirror_event`.

This allows the intended device test to prove the complete path: first event establishes a baseline; a changed second URI produces `MirrorAction::PlayTrack`; the native adapter asks the follower's own Spotify app to play it.

Future shared UI work must follow `docs/PRODUCT_REQUIREMENTS.md` and the approved reference in `docs/UI_REFERENCE.md`, including the stateful **▷ Track Mirror / ⇄ Track Mirror** primary-control meaning (or native equivalent), a single glyph+label click/tap target, visible Track Mirror identity, non-obstructive controls, explicit Mirroring ON/OFF wording, immediate application of changes, and self-dismissal of completed quick-control interactions.

## Build/CI status

GitHub Actions verifies the framework-independent Rust core and performs a Linux `cargo check` of the Tauri/Rust bridge.

The core test is green.

The first bridge compile exposed an upstream compatibility break between `tauri-plugin-deep-link 2.6.2` and newer `rust-ini 0.21.x` `ParseOption` fields. Track Mirror pins Linux resolution to `rust-ini = 0.21.1` as a narrowly documented compatibility workaround while upstream catches up.

Current CI does **not** yet prove that the Kotlin Android project or Swift iOS project compiles against the native Spotify SDKs. Those platform builds remain validation work.

The phone remote-control MVP adds syntax checks for its Python server, Spicetify JavaScript bridge, and shell install/rollback scripts.

Separate unmerged desktop-native work exists on `desktop-native-playback`; it must not be confused with the legacy Spicetify proof-of-concept update.

## Earlier standalone mobile prototypes

The earlier files under `android/` and `ios/` remain useful as adapter experiments/history, but they are no longer the canonical home of Track Mirror mirroring rules. Their Spotify-specific responsibilities are being folded into `plugins/spotify-playback` so all platforms consume the same Rust decisions.

## Legacy Linux proof of concept, launcher, and rollback

The existing Linux Spicetify implementation remains available for use while the replacement Linux Rust/Tauri application is developed and tested.

Relevant paths include:

- `spicetify/track-mirror-friend-activity.js`
- `spicetify/track-mirror-dom-uri-probe.js`
- `spicetify/track-mirror-playback.js`
- `spicetify/track-mirror-remote-bridge.js`
- `scripts/track-mirror-launch.sh`
- `scripts/track-mirror-remote-server.py`
- `scripts/track-mirror-remote-info.sh`
- `scripts/install-desktop-launcher.sh`
- `desktop/track-mirror.desktop.in`
- `scripts/install-track-mirror.sh`
- `scripts/restore-spotify.sh`
- `docs/INSTALL_AND_RECOVERY.md`
- `docs/REMOTE_CONTROL_MVP.md`

The ordinary Spotify installation remains separate. The working proof of concept should not be removed or broken merely because the replacement Linux build is under development. Cutover occurs only after the replacement is functionally reliable and the repository owner approves it.

The proof-of-concept UI is also the current reference implementation for the cross-platform quick-control experience described in `docs/UI_REFERENCE.md`.

## Key design decisions

1. Mirror metadata/state only; do not transmit Spotify audio.
2. The follower's own Spotify account/client initiates playback.
3. Preserve a clear distinction between source-listener state and follower playback session.
4. Prefer robust client integration over screen-dependent OCR.
5. Prefer exact track identifiers already present in source state over repeated catalog search.
6. Keep platform-specific discovery/playback adapters separate from portable mirroring concepts.
7. Rust is the canonical home of portable Track Mirror product logic.
8. Tauri is a replaceable shell/bridge, not a required dependency of `track-mirror-core`.
9. Native platform adapters execute platform calls but do not independently implement mirroring policy.
10. Do not distribute patched Spotify binaries or claim authorship of third-party Spotify SDK binaries.
11. Every local Spotify patch/modification path must retain a rollback path.
12. Preserve a written development/authorship record distinguishing repository-owner design decisions from AI-assisted implementation.
13. Do not assume mobile Spotify exposes desktop Listening Activity; source observation and follower playback remain separable.
14. Track Mirror controls must not permanently cover or obstruct host-application content on any supported platform.
15. The current Spicetify Linux build is a working proof of concept and temporary usable implementation, not the permanent Linux architecture.
16. Keep the legacy proof of concept available until the replacement Linux build is validated and approved for cutover.
17. The primary Track Mirror app/control surface must visibly identify itself as **Track Mirror** without requiring hover or prior interaction.
18. The approved primary state cue is **▷ Track Mirror** for OFF and **⇄ Track Mirror** for ON, or a native equivalent preserving the same meaning; glyph/icon and label must be one clickable/tappable control and the state cue must be visually prominent.
19. Source selection and Mirroring ON/OFF quick actions must apply immediately and should automatically dismiss their transient control surface after completion across phone, tablet, and desktop builds.
20. Closing/dismissing a quick-control surface is never equivalent to disabling Track Mirror; only the explicit Mirroring ON/OFF control changes mirroring state.
21. `docs/UI_REFERENCE.md` is the canonical cross-platform visual/interaction reference, derived from the approved working Spicetify control implementation.
22. The desktop/server is the authoritative holder of active follow state for remote-control use; phones/tablets may act as lightweight controllers that switch targets or stop following without duplicating the desktop source-observation stack.
23. The phone remote-control MVP is prioritized ahead of completing the full native Android application, but its transitional Spicetify transport must remain replaceable by the canonical Rust/Tauri host transport.

## Android Listening Activity static research — 2026-11-19

Recovered October 28 static APK analysis shows an obfuscated presence-subscription processing path: `p.n5c0.a(String)` creates a `SubscribePresenceRequest.PusherChannel`; `p.iz10.o` calls `p.d4c0.f` and processes a `PresenceResponse` containing `UserActivity` records via `p.n5c0.b`. The exact descriptive class `ListeningActivityPresenceDaemon` was absent from the class index, but that is not proof the feature is absent. Live availability, authorization, channel identifier provenance, and field-to-track mapping remain unverified. See `docs/ANDROID_LISTENING_ACTIVITY_RESEARCH.md`. This exploratory lead does **not** displace the working Linux proof of concept or phone-remote priority.

### Cloud comparative test (November 19, 2026)

A cloud GitHub Actions job on draft research PR #3 downloaded a public XAPK variant of Spotify Android 9.1.92.3058. Its extracted base APK SHA-256 `bf9ae85fee0e7b4a3ba07e444288dc88003381f865dff5475dad266835858dba` differs from the archived original `c26e20a8ce9db36fd0b6021542c75abcaf4e923557b8a21058b502e295d62928`. A comparative JADX run created sources for `p.n5c0`, `p.d4c0`, `p.iz10`, and `p.w2c0`, with errors reported for the last two; the presence request and UserActivity mapper symbols persist. No live user activity source or third-party API access was established. Details: `docs/ANDROID_LISTENING_ACTIVITY_RESEARCH.md`. Desktop/Tailscale untouched.

### Verified field mapping (November 19, 2026)

A second cloud run **44649820911** successfully generated and encrypted seven relevant classes from the separately fingerprinted public comparison APK, then saved the encrypted artifact privately in ChatGPT Library: `/Track Mirror/track-mirror-presence-fields-encrypted-source.zip`. The owner-held key and decryptor remain privately archived at `/Track Mirror/track-mirror-private-research-recovery.zip`. Decryption and archive integrity were independently verified. Static protobuf fields: `UserActivity.username`; `ListeningActivity.entity_uri`, `is_playing`, `timestamp`, optional `context_uri`. A mapping method transforms these into an optional timestamp in milliseconds, URI fields, and play status. This identifies the source *field*, not authorized live data access. See `docs/ANDROID_LISTENING_ACTIVITY_RESEARCH.md`.

## Cloud-first Following event pipeline — November 19, 2026 (draft)

**Human product direction:** Spotify's existing **Follow** relationship plus the source listener's enabled Listening Activity sharing constitutes the intended visibility context for Track Mirror. Do not add an extra consent prompt merely to read activity that the follower already sees in their own Spotify client. Still respect privacy settings, disappearing rows, and the distinction between visible activity and authorization to call proprietary private endpoints. Spotify's developer-policy and commercial restrictions remain a separate release assessment.

Draft implementation in **PR #4**, branch `feature/follow-activity-event-pipeline`:

- Existing `spicetify/track-mirror-dom-uri-probe.js` remains the source of exact track URIs visible in a followed user's Listening Activity.
- Existing `spicetify/track-mirror-remote-bridge.js` additionally publishes the **selected** friend's observed track via a loopback-only `POST /api/event`; no Spotify private endpoint/OAuth call is introduced and the local working mirror logic is not replaced.
- Existing Python desktop remote server adds paired `GET /api/event?after=N`; tracks are 90-second RAM-only metadata events; stop/switch clears the last event; source publishes are rejected if mirroring is off or the listener is not selected.
- Rust `track-mirror-core/src/source.rs` normalizes visible activity into the existing portable `MirrorEvent` (no new conflicting event protocol). It does not fabricate pause state, position, or non-track entities.
- Cloud tests: Rust normalizer and engine tests **passed**; HTTP and mock-Spicetify bridge tests **passed** after correcting a strict URI-regex anchor. Tauri Linux application compile **passed** after fixing two pre-existing build obstacles in the draft branch: a missing `serde_json` application dependency and an absent `icon.png` file (the latter supplied as a temporary CI-only PNG, not a production asset). Final verified cloud run: **44653835861**, all three jobs green. The paired Android phone web remote now displays the latest fresh selected-source track URI without commanding playback. No live desktop/Android session was run and no working installation was changed.

Four-goal handoff: `docs/FOLLOW_ACTIVITY_EVENT_PIPELINE.md` on the draft branch. The first private encrypted APK research archive and the expanded seven-class version remain preserved in the owner's ChatGPT Library. CI tests store only Track Mirror's authored source and synthetic test fixtures, never Spotify's decompiled source.

## Open technical questions

- Migration of the phone remote-control transport from the transitional Spicetify bridge into the canonical Rust/Tauri host.
- Android lifecycle/background behavior once live transport is added.
- iOS app-switch/background limitations for continuous mirroring.
- Real-device behavior of the Tauri/native Spotify bridge.
- Spotify developer-app registration details, including Android signing fingerprint and Apple bundle configuration.
- Timing, seek-position, pause/resume, and drift-correction behavior beyond the first track-change milestone.
- Fallback behavior when the exact track is unavailable in the follower's market/account.
- Authorization and platform-policy limits for third-party use of Spotify's private endpoints; no extra consent prompt is needed simply to observe the source user's enabled activity that is already visible to the follower.
- New Linux Rust/Tauri source/playback adapter details and migration criteria from the Spicetify proof of concept.
- Windows 11 and macOS source/playback adapters.
- Whether the current desktop Listening Activity DOM remains stable across Spotify updates while the proof of concept remains in use.

## Legal / platform review status

Preliminary review only. The project is intentionally designed around metadata/state mirroring rather than audio rebroadcasting. Spotify Terms, Developer Policy, App Remote restrictions, Apple/Google distribution rules, and third-party licenses must be re-checked against the implementation actually shipped before public release.

## Canonical repository

`AaronFeldman/track-mirror`

## Next implementation milestone

1. Validate the lightweight phone remote-control MVP against the live Spicetify desktop build: phone displays the desktop friend list, switches the selected friend, and stops following.
2. Keep the legacy Spicetify proof of concept usable while replacement development continues.
3. Move the proven remote-control semantics behind the canonical Rust/Tauri desktop host so the same phone controller can survive removal of the transitional Spicetify bridge.
4. Treat the approved stateful **▷ Track Mirror / ⇄ Track Mirror** control, single glyph+label click/tap target, prominent state cue, and self-dismissing quick-control behavior as acceptance criteria for every new platform UI.
5. Obtain/register Track Mirror's Spotify developer application identity and callback configuration without introducing a client secret into the app.
6. Generate/build the Tauri Android project, fetch Spotify Android App Remote through the repository script, and compile the Kotlin plugin.
7. Run the first physical Android-device playback test: configure Spotify, authorize, arm, baseline one URI, inject a changed second URI, and confirm the follower's Spotify app plays it.
8. Develop the replacement Linux Rust/Tauri path in parallel using the same shared architecture and the approved cross-platform UI requirements.
9. On a Mac/Xcode environment, build the same Tauri/Rust core with the Swift plugin and repeat the equivalent iOS physical-device test.

## KDE Connect desktop-side command updater — November 29, 2026

The owner requested a **single fish-compatible desktop script** that automatically updates the existing KDE Connect Run Commands presented on the Samsung phone, without handling or editing the phone. The following commands are to be retained/installed: **Follow Amanda**, **Follow Solomon** (`solomon20000000`), **Stop Following**, **Start Spotify / Track Mirror**, **Turn On Mirroring** (resume last selected listener), **Kill Spotify**, and **Restart Spotify** (kill then relaunch). The first three were documented working in October 2026; the four additional commands were not known to be previously installed.

**Created and saved in the owner's ChatGPT Library:**
- `/Track Mirror/update-track-mirror-kde.fish` — fully self-contained fish installer, SHA-256 `4be642dbb81741ad91b1cc9b58e8dcd9c59397eca7d63bc984d9def01f06faba`
- `/Track Mirror/kde-connect-track-mirror.py` — readable Python updater source, SHA-256 `7e612c79c979fcf1ab922b302eaae63e1a41f34ffcf2aa7aa609992dc4aef9cb`

Run from the Linux desktop, **without sudo**: `fish ~/Downloads/update-track-mirror-kde.fish`. The fish script embeds its complete Python updater and does not require downloads or access to GitHub. It detects existing paired KDE Connect device configs, preferring Samsung/Galaxy and any device with existing Track Mirror commands; preserves existing command UUIDs and other users' unrelated KDE Connect entries; creates a dated backup; installs `~/.local/bin/track-mirror-kde-control`; and sends KDE Connect's `org.kde.kdeconnect.config.configChanged` session D-Bus signal to refresh the phone's presented command list. It does not launch or kill Spotify while installing. The Kill/Restart action affects only the current user's `spotify` executable processes if deliberately invoked.

**Tests performed in an isolated synthetic Linux environment:** the Python editor parsed an existing KDE `[General] commands="@ByteArray(... )"` configuration; updated the three pre-existing Track Mirror entries while preserving their keys and an unrelated Lock Screen entry; added the four new commands; wrote a verified updated file; created a backup; passed `bash -n` on the generated command helper; and a second run was idempotent with no duplicates. Python syntax passed. The *actual desktop, Samsung phone, KDE Connect session, and fish interpreter on the owner's machine have not been accessed or tested*, so real-world command execution remains to be validated when the owner runs the installer. The existing Track Mirror remote server must be installed for follow/stop/start workflows.

**2026-11-29 KDE Connect installer correction:** The first generated updater (SHA-256 `4be642db...`) FAILED preflight on the owner's actual desktop KDE Connect configuration with JSON error `Expecting property name enclosed in double quotes` because Qt `QSettings::IniFormat` escapes JSON a second time inside the `@ByteArray(...)` value. **It made no writes.** Corrected replacement is `track-mirror-kde-fix.fish` (SHA-256 `5a587a636a112a69d48765d4b218739effaae4017362f611fe92886cc80ac5f8`) and updated canonical Library `/Track Mirror/update-track-mirror-kde.fish` plus readable Python `/Track Mirror/kde-connect-track-mirror.py` (SHA-256 `27b96f254050aafcdab388653e22be3d7cd86beb56b7192d24c905aa6f77b8aa`). Repairs two-layer Qt escaping on read/write and newline-preservation bug in `[General]`, tested using KDE-format fixture preserving unrelated entries/UUIDs, idempotency, dry-run, bad-format no-write. Five tests passed in isolated environment. Still **not tested live on the owner's KDE desktop after correction**; owner must download and execute repaired installer. No phone editing.

## KDE Connect Friends-panel automation — November 29, 2026

**User requirements:** Follow Amanda, Follow Solomon, Start Spotify / Track Mirror, Restart Spotify, and Turn On Mirroring must automatically reveal the Spotify **Friend Activity** right sidebar. Stop Following and Kill Spotify remain independent. Single fish-compatible updater should be downloadable as exactly `update-track-mirror-kde.fish` (to match `./update*`), owner-executable by default; no code-copy blocks, manual phone edits, or sudo.

**Delivered and stored in private ChatGPT Library /Track Mirror:** `update-track-mirror-kde.fish` (SHA-256 `7f989c26e5be5a13fbd5b9310dbc6da055e5bce6231d79540735898269ba1077`, POSIX file mode 0700), `Track-Mirror-KDE-executable.zip` (one executable fish script with Unix permission 0700 preserved), readable source `kde-connect-track-mirror.py`, `track-mirror-open-friends.js`, and `track-mirror-friends-panel-signal.py`. Browser downloads may drop standalone script executable bits, so extraction from ZIP is recommended.

**Design:** The fish installer includes all necessary Python/JavaScript compressed inside the script, runs locally with Python3, preflights Qt double-escaped KDE Connect INI command JSON, backs up configuration, preserves KDE Run Command UUIDs and unrelated commands, and installs the desktop helper with mode 0700. Installs an isolated Spicetify extension (`track-mirror-open-friends.js`) to locate and click Spotify's **visible** Friend Activity UI button at startup and on command without overlays or private APIs. Installs and starts a loopback-only Python 127.0.0.1:8766 signal server that emits a monotonically sequenced open-panel request; local helper sends it on Start, Restart, Follow Amanda/Solomon and Resume, including when Spotify is already open. Friend panel extension polls 8766 and avoids blindly toggling an already-open panel. Existing 8765 Track Mirror mirroring state API and Spicetify playback extension are unchanged. Spicetify apply may reload Spotify, but installer itself never explicitly kills/restarts it.

**Validation:** Synthetic Qt-format KDE Connect config tests passed including original UUID preservation, unrelated commands preserved, idempotency, read/write escaping, no-write on preflight errors. Additional full installer fixture passed with fake Spicetify (`config extensions`, `apply`), and a no-duplicate second run; actual 8766 HTTP service test passed including rejecting untrusted Origin; Node JS startup tests passed. Standalone compressed Python payload dry-run passed. No live KDE Connect/Samsung/COSMIC/Spotify panel click validation performed. First installer had previously failed on actual Qt command escaping; this is the replacement.

## Daily Mix takeover — December 5, 2026

**Verified by the owner on the working desktop:** Spotify's automatic Daily Mix playback physically switches the interface away from Listening Activity. Treat this observed behavior as verified, not a hypothesis requiring the owner to reproduce it. Because the desktop proof of concept uses the visible Listening Activity DOM, this can interrupt subsequent track discovery. The owner approved both protections: prevent independent Spotify playback while Track Mirror is ON and automatically restore Listening Activity if Spotify replaces it. Both protections must cease when mirroring is OFF; normal playback preferences and KDE Connect commands must remain intact.

A replacement single-file desktop updater, `update-track-mirror-follow.fish`, was produced (SHA-256 `5860b4910871236779b43c550c00ed702df790ed54e9c9252dd35546afeeabca`, mode 0700 in the build environment). It incorporates the prior continuous-follow repairs and patches the existing playback and panel extensions. Uses documented player events and a 350 ms fallback watchdog to pause unrelated playback, including Daily Mix, and the existing BuddyFeed panel opener with cancellation scoped to the follow generation. No global autoplay setting or queue deletion; a newly started unrelated track may briefly be heard before pause. If a legitimate newly observed track was paused by the guard before recognition, the playback path can start it. Synthetic guard tests passed for unrelated playback, legitimate next track, pending playback, same-track repeat, OFF behavior, target reset, and cancellation of outdated panel requests. The actual stored panel extension passed syntax and idempotence checks after patching. The updater itself and new protections have not been tested against live Spotify on the owner's desktop. Browser downloads may strip the executable bit. No live installation or main-branch playback code was modified in this step.

## Live phone remote status and playback control — December 5, 2026

Owner requested that the remote reflect current Track Mirror status and start/stop playback. Design decision for the initial implementation: enhance the existing paired phone web remote, rather than make KDE Connect's static Run Commands list pretend to be a live status display. Preserve the KDE commands and existing pairing token. Separate Play/Pause from Follow/Stop Following: Pause holds local playback while mirroring remains enabled and observations continue; Play resolves the latest visible source track, resuming the same current track where practical. When mirroring is off, Play/Pause operates normal Spotify. Show actual desktop-reported mirroring state, selected listener, playback state, current local track title, and status; expire the connected indicator after eight seconds without a heartbeat. New transport command has separate sequence and acknowledgment, existing token authorization, cross-origin checks, and rejects commands while the desktop bridge is stale.

Prepared `update-track-mirror-remote.fish` (SHA-256 `43ad7411bd53c2c3dd2c8e323adc85b5e998e49ba89dceeaaed1b5166c98d5e1`, mode 0700 in build environment), a self-contained desktop updater. Requires the December 5 active-follow protection v2 installed first. Patches the installed playback extension, remote bridge, local Python server and phone HTML, with structural preflight, backup, verified server-process identity before restart, and attempted rollback. Existing KDE configuration unchanged; no main-branch runtime source replaced. Synthetic JavaScript fixture tests passed hold, successive observations while held, latest-track resume, same-track resume, OFF transport, bridge heartbeat/ack and deduplication. HTTP fixture tests passed stale connection, authorization, cross-origin rejection, invalid action, command acknowledgment; UI patch syntax and idempotence passed. No live desktop or phone testing; full installed source compatibility is checked by the updater at run time, and fish interpreter was not available in the build environment. Browser may strip executable bit. Phone uses existing paired web remote; if necessary run `track-mirror-remote-info` privately on desktop for pairing URL. Do not share pairing token.

## KDE Connect live status and transport — December 5, 2026

Owner clarified that the actual phone remote is KDE Connect Run Commands, not the paired browser UI. The status must appear within KDE Connect. Produced a standalone desktop updater `update-track-mirror-kde-status.fish` (mode 0700) that requires the prior live remote v1 update for confirmed status and transport. It installs a systemd user service polling the existing loopback state endpoint every two seconds and changes a stable status-command label only when reported status changes. It uses existing Qt INI serialization and KDE configChanged D-Bus refresh, preserving existing command UUIDs and unrelated commands. Adds Play Spotify and Pause Spotify commands using the existing acknowledged transport endpoint; tapping the status row explicitly refreshes it. Only targets device configs with installed Track Mirror KDE commands. No phone-side installation, no browser, no changes to existing playback extensions or KDE controls. Synthetic status/merge/Qt roundtrip tests passed, including OFF, PAUSED, disconnected, idempotency and stable IDs. Real systemd/KDE/Android refresh behavior remains untested. Backups and rollback of installation files/configuration are included; browser may strip executable mode. If the previous live remote update was not installed, preflight stops without changes.


### Active-follow updater compatibility correction — December 5, 2026

Owner reported the previous follow updater failed preflight with `unrecognized source section:       while (Date.now() < deadline) {`. That updater computes all changes before writing, so this failure did not alter installed extensions. Replacement under the same canonical filename `update-track-mirror-follow.fish` (SHA-256 `29268406447d2424858556db23ada804bf2cc16beac055f53cd7cd1503bf2a52`, build mode 0700) retains continuous-follow and Daily Mix guards plus remote-v1 compatibility. If exact patching of a recognized Track Mirror panel opener fails, it substitutes the stored BuddyFeed-compatible panel extension with generation-scoped cancellation, preserving the prior file in the existing backup process. Checks passed for stored panel source, embedded KDE installer panel source, differing loop whitespace and comparison, repeat installation, unrelated-source rejection, and JS syntax. The owner's installed panel source was not inspected directly, and live installation is not yet verified. Run corrected follow updater, then remote updater, then KDE status updater; do not rerun old KDE installer merely to fix this error.


### KDE Connect confirmed follow and desktop popup correction

Owner reported that the Track Mirror desktop friend-selection modal stays open until manually closed after selection through KDE Connect, and Android Run Commands still shows no status. The requirement is explicit real-time confirmation that a Follow command was applied, plus a persistent status indicator within KDE Connect. This refers to the Track Mirror modal, **not** the Spotify Listening Activity sidebar; retain the approved automatic Listening Activity restoration. 

Replacement `update-track-mirror-kde-status.fish` (SHA-256 `b9d23f23f6c7a8046afd851c1c90ca7e2705a654e379411aa57a5446ab793e29`, mode 0700) combines existing compatible prerequisite patches and the KDE status installation. The desktop bridge explicitly dismisses only the marked Track Mirror modal following an applied follow/stop command and reports an instance-scoped follow sequence acknowledgment. KDE follow/resume/stop commands preserve their original UUIDs, invoke the existing desktop helper and wait for confirmed actual state matching the requested action; a KDE ping message confirms success or reports no confirmation. The persistent status row reports pending, confirmed ON/OFF, playback/paused, and offline; refreshes every two seconds with periodic D-Bus reannouncement. Existing Play/Pause and unrelated commands preserved. Synthetic tests passed for scoped popup dismissal, confirmed versus mismatched target, status transitions, Qt serialization and stable IDs. Full live installation and Android list refreshing/notification display remain unverified. Installer may apply/restart the existing local server; restart Spotify after installing. No additional phone app or browser required.


### KDE Connect Play Spotify correction — December 5, 2026

Owner reports Play Spotify is not working. The existing remote Play method merely clears the held state and invokes a source scan, then acknowledges without verifying that playback actually started. This is a confirmed source-code defect, not proof of the only cause on the live installation.

Produced focused desktop updater `update-track-mirror-play.fish` (SHA-256 `2cd4fa375008b1f68b9922a05819f2f9fe6889370b5b04b3c664f8dc6576645b`, mode 0700). Requires the existing remote and KDE status updates; patches their installed playback, bridge, and status helper plus optional web status display. Explicit Play refreshes visible observations, resumes the selected friend's latest available URI, falls back to last-known followed URI or loaded track if none, resets the guard's repeat/paused state, and checks actual Player.isPlaying and target URI before success. Failed commands are retired with explicit failure, not replayed automatically; KDE status shows the failure. Pause continues to hold playback while following. Existing Daily Mix guard, popup dismissal, friend selection, and KDE command UUIDs/configuration are unchanged. Backup and rollback included. Synthetic tests passed for same URI resume, pause, changed URI, independent Daily Mix rejection, last-known fallback, repeated URI, OFF playback and failed start. Prior transport block extracted from existing updater; bridge syntax/idempotence and status helper syntax/idempotence/failure label tested. No live Spotify, fish interpreter, or actual phone test. Restart Spotify after install.


### Manual source skips and remaining selection popup — December 6, 2026

Owner's live report: following Amanda works for her automatic track progression, but her manual song changes stop the follower and require a manual restart. Screenshot shows the Track Mirror friend-selection popup remaining open, mirroring ON, status “waiting for Amanda.” This confirms the popup symptom and owner-reported manual-change behavior, not the internal Spotify cause.

Prepared `update-track-mirror-follow-recovery.fish` (SHA-256 `30ed917fb18fb6e06ba8ca617e1a8ab08be4a6a30d137d2680def9e23e11f75a`, mode 0700). Focused installed-source patch requires active-follow and live remote prerequisites; preserves existing KDE configuration and status services. Distinguishes pending URI from confirmed playing URI, retries unconfirmed playback on fresh source observations, resumes legitimate guard-paused track, serializes guard pause and mirror requests, gives unrelated URI a short discovery grace period, and avoids suppressing playback with no identified source. Explicit Pause remains a hold. Removed unreliable same-URI repeat/seek heuristic; unrelated-URI autoplay guard remains. Scoped modal dismissal uses marked content or identified Track Mirror dialog and fallback close control, independently of source availability. Synthetic Node tests passed initial paused track, changed URI loading paused, failure retry, hold, unrelated autoplay guard, guard-paused legitimate track, unchanged completed URI, unknown source, OFF, and scoped popup hide/fallback. Python and inserted JavaScript syntax checked; actual installed file compatibility and live Spotify behavior untested. Fish interpreter unavailable in build environment. A manual change must still become visible to the desktop's source adapter; no claim that Spotify publishes every manual change. No server/KDE changes in this repair.


### Popup-only lifecycle repair — December 6, 2026

Owner reports the Track Mirror selection popup still fails to auto-dismiss after previous recovery patch. Reopened actual previous updater payloads. Earlier dismissal depended on remote handler and a limited set of modal selectors. New focused updater `update-track-mirror-popup.fish` (SHA-256 `2bee745a1e14daf8a4a380033d1086bce9efe8f2a00f24788b1cb2e39e524ab7`, mode 0700) schedules dismissal from both shared friend-selection and enable/disable setters, even for repeated remote selections; local selection while OFF also dismisses. Scoped to Track Mirror's marked content or exact title/form; includes generic-modal and known Spicetify close-button selectors, tries the actual X handler then PopupModal.hide, with bounded retries and generation protection for a newly opened popup. No changes to playback logic, guard, remote server, KDE config or Listening Activity. Backs up installed playback extension, checks enabled configuration and applies Spicetify; rollback on failure. Synthetic tests passed patch idempotence, JS syntax, scoped X, fallback hide, unrelated modal, newly opened modal and duplicate command cases. Actual desktop markup and live dismissal remain unverified; fish unavailable in build environment. No claim that this establishes the root cause of previous live failure.


### Remove blocking popup dependency — December 6, 2026

Owner confirms popup-only v5 still remains open and prevents play/following. Do not continue guessing Spotify modal selectors. Replaced the modal design with a temporary in-flow native friend dropdown and ON/OFF button adjacent to the existing labeled Track Mirror topbar control. No backdrop, dialog, focus trap, fixed overlay, or PopupModal API call. Local and remote shared setters remove the inline controls; existing topbar click toggles them. This is an assistant-selected implementation change to address the owner's blocking-popup report, not a separately approved new UI design. The replacement single-file updater `update-track-mirror-popup.fish` (SHA-256 `cefc465b8724ba5c66e93ad90e0fa904487de8e15e8aa96b83e32d35da9e4fa0`, mode 0700) patches only installed playback UI code, backs it up, applies Spicetify, and prints installed-source hash. Requires complete Spotify restart to discard old modal. Tests passed using synthetic DOM and three structural source variants, including prior v5 patch: no PopupModal references, preserved playback fixture code, local selection, same-friend remote selection, ON/OFF, toggle, Escape, and unrelated dialog untouched. Actual installed source, toolbar fit, Spotify reload, and live playback remain unverified; fish interpreter unavailable. KDE configuration, remote bridge and Listening Activity protections unchanged. If old centered popup still appears after successful installation and restart, investigate whether the running client loads the patched extension rather than patching selectors again.


### Automatic pause lockout — December 6, 2026

Owner reports that when Amanda manually changes songs the follower stops, and pressing Spotify Play immediately turns playback off again. Treat that observed symptom as verified. Inspection of the actual December recovery and transport updater payloads confirms the guard can repeatedly pause any local track differing from the last observed source URI, even after a manual Play request; stale friend data can therefore cause a lockout. The exact live cause is not independently established.

Produced `update-track-mirror-playback-unlock.fish` (SHA-256 `07cd0d1b03f211442044cec6fab9bedbffb6ac6987c2c22d864ab44f0c3d36db`, mode 0700). Deliberately removes automatic pause on mismatched URI rather than adjusting its timing again. Explicit remote Pause remains a one-shot action that holds automatic mirroring; native Play releases a confirmed remote hold. Keeps existing source detection, track-change recovery, panel logic, inline selection controls and KDE status/command configuration. Logs distinct source/player mismatches without pausing. Trade-off: independent Spotify playback (including Daily Mix) is no longer automatically stopped; the next fresh followed-track observation can still switch playback. Installer structurally checks installed source, backs up playback JS, applies Spicetify and attempts rollback on failure. Actual prior guard/transport payload syntax and idempotence checked; synthetic Node tests passed mismatch, explicit Pause, native Play release, remote Play and OFF. No live desktop or fish interpreter test. Restart Spotify completely after installing. If manual song changes still fail, obtain actual source observation and player state logs rather than add another pause guard.


### Desktop freeze/crash after playback-unlock — December 6, 2026

Owner reports desktop Spotify freezing and crashing following the playback-unlock update. Treat reported instability as verified; exact internal cause and installed source are unverified. Stop layering speculative playback patches. Reopened actual unlock and preceding recovery installer payloads. Unlock installer creates a pre-change backup in `$XDG_STATE_HOME/track-mirror/nonblocking-playback-*/track-mirror-playback.js` (defaults to ~/.local/state). Produced targeted `update-track-mirror-crash-rollback.fish` (SHA-256 `d2eb87feadc169db50770b070260c49ec5e33003f973fc5c618171550f54bbc9`, mode 0700). It restores only a backup whose exact original unlock transformation reproduces the currently installed extension, refuses mismatches/later edits without writing, retains the removed version in a separate recovery backup, and applies Spicetify with attempted rollback on failure. Existing popup, remote bridge, KDE and other extensions untouched. Synthetic filesystem and fake Spicetify tests passed dry-run, mismatched source refusal, exact restore, unrelated file preservation and repeated invocation. Fish and live desktop unavailable. This restores the prior automatic-pause guard and may restore its known lockout symptom; not a solution for manual skips. Prioritize stability; if instability persists obtain actual crash diagnostics and installed source before modifying again.


### Minimal automatic-pause removal following crash rollback — December 6, 2026

Owner reiterates that the original defect is playback being blocked immediately after Amanda manually changes tracks. Rollback is not a resolution because it restores the automatic pause guard. Inspected actual recovery, unlock and rollback payloads: the recovery guard can repeatedly call player.pause() at 500 ms spacing when the local URI differs from the last source URI. New focused updater `update-track-mirror-pause-fix.fish` (SHA-256 `e0afb983f7dcf582c6a2b3fd682d6811158513f62c015a74956fee1eac87b9b5`, mode 0700) replaces only protectFollowPlayback() with a no-op; no new timers, scans, handlers or transport wrappers. Explicit remote Pause method and other logic unchanged. Requires the post-rollback v4 guard and refuses unrecognized source. Backups and attempted apply rollback included. Python syntax, Node syntax and focused synthetic fixture (no auto pause, explicit pause fixture unchanged), idempotence and incompatible-source refusal passed. Full installed source and live Spotify not tested; no fish interpreter. Independent playback is no longer suppressed; the underlying crash cause and source observation behavior remain unverified. If instability or missed manual changes persist, collect actual installed extensions and runtime diagnostics rather than continuing speculative changes.


### Consolidated stability repair from actual installed source — December 7, 2026

Owner reports Spotify window (not COSMIC or the whole desktop) turning black/crashing after minimal pause removal. Supplied `track-mirror-installed.txt`, concatenation of six installed JS files. Source confirms automatic pause was already disabled v7. Found repeated whole-document scan at 200 ms, repeated overlapping subtree link enumeration, watchdog and retry loops, diagnostic resolver present (whether enabled unknown), and missing prior explicit Play confirmation in installed bridge. No crash log supplied; exact crash cause remains unverified.

Produced `update-track-mirror-stability.fish` (SHA-256 `4b9bd2160a15f2c48370b580b0f161f0bf9ce8ad479430ffc766bfb80a74f7a0`, mode 0700). Replaces five installed extensions from the actual uploaded snapshot using per-function-body hashes and fail-before-write preflight, not incremental speculative patching. One panel-scoped scanner at 1500 ms, change-only events, exact track links, no global MutationObserver or broad URI fallback, obsolete resolver inert. Serialized automatic playback with at most one retry, explicit remote transport confirmation, no automatic pause, no recurring panel restoration watchdog. Preserves inline topbar controls, existing panel opener on startup/KDE requests, selected friend, remote protocol, and KDE status service/configuration. If Spotify unmounts Listening Activity and no source is available, the scanner waits; reopening it may be necessary. Independent Daily Mix playback not blocked. No changes to Spotify preferences or server. Installer backs up sources and attempts restore/reapply if apply fails. Verified Node syntax; fixture tests passed manual skip loading paused, unchanged source, absent panel, failed request retry, Pause/Play, serial execution, OFF and exact snapshot installer preflight, mismatch refusal, failed apply rollback, preservation of panel opener, idempotence. Actual Spotify DOM compatibility, live desktop stability, and fish interpreter not tested. No crash logs yet. Do not rerun earlier updaters after this replacement.


### Controlled stability isolation — December 8, 2026

Owner reports unmodified Spotify stable, Spicetify without Track Mirror stable, and local mirroring with only friend-activity, DOM URI probe and playback extensions apparently stable. Re-enabled remote bridge with KDE status user service stopped and panel opener still disabled; owner reports this also seems stable. These are preliminary live observations, not proof of long-duration stability or a unique crash cause. Owner requires automatic access to Listening Activity, either through opening the sidebar or obtaining equivalent data without the sidebar. Next controlled test: enable only the existing open-friends extension in addition to the four working extensions, leave KDE status service stopped, and test startup and remote-command sidebar opening. Existing opener responds to startup and 8766 open-panel requests; the consolidated playback extension does not continuously force the panel open. Background source observation with sidebar unmounted is not established. Do not reintroduce continuous status refresh or modify source during this isolation test. Stopping a user service does not necessarily prevent it restarting on subsequent login.


### Bounded sidebar opening correction — December 8, 2026

Owner confirms existing opener failed after re-enable/restart; screenshot shows Now Playing sidebar and Track Mirror ON. Extracted opener from actual uploaded installed source; SHA-256 b062e12f76b8ac79437512c8f3e217ce1e7593d78e52bedbe9c7fdd39e06b3ba exactly matches Dec 8 diagnostics. Existing panelIsOpen incorrectly accepts API BuddyFeed ID plus any visible sidebar (or missing sidebar). Produced single-file owner-executable update-track-mirror-sidebar.fish, SHA-256 8f33b63917ddca65c36392daf797e8ce5ab2fafca1269155efc0d1bab5a0538e, replaces only exact verified opener. Requires actual visible BuddyFeed content or matching visible heading inside sidebar, prioritizes visible native control, bounded three attempts per request, two finite startup checks at 1.5 and 10 seconds, nonoverlapping 8766 command polls at 1.5 seconds after completion with 2.5-second fetch timeout. No ongoing forced reopen watchdog; no change to playback, remote bridge or KDE status service. Synthetic Node test passed false positive rejection, actual visibility, no redundant toggle, API fallback, final startup scheduling; Python installer fixture passed rollback, exact replacement, idempotence and mismatch refusal. Fish and live Spotify untested. Exact cause of failed opening remains unverified. If unsuccessful obtain live panel DOM/API state before further selector changes. Owner requires one-click copy for commands and script use.


### Listening Activity preference prerequisite — December 8, 2026

Owner's Spotify Settings screenshot confirms Display > "See what your friends are playing" was OFF during failed sidebar-opening tests. Owner reports a Spotify update turned it off and directs that Track Mirror check and keep this setting ON. Treat disabled setting as observed; update causation is owner report, not independently established. New requirement: verify this local display preference at startup and restore it if disabled, preferably outside Spotify renderer before startup if the exact persisted preference is verified, with bounded verification and no continuous DOM scanning/status monitoring. Do not alter "Share my listening activity on Spotify" or other privacy settings. No verified preference key or storage mechanism for installed version yet; obtain narrow read-only preference evidence before modifying. This finding may explain failed sidebar opening but does not establish cause of earlier renderer crashes. Preserve currently stable playback and keep continuous KDE status service stopped.


### Listening Activity setting identification and event-driven protection — December 8, 2026

Owner supplied installed Spotify settings source: settings.showFriendActivity renders value from isActive returned by the BuddyFeed panel hook and onSelected sends BUDDY_FEED_BUTTON_CLICK. This UI is tied to active panel state, not an independently identified persisted preference. Do not invent a prefs key or change listening-activity sharing/privacy. Spicetify documents Panel.subPanelState and setPanel. Produced update-track-mirror-listening-activity.fish (SHA-256 28464c6ce5ae5b23dfbc1baf8f9b74721b39baa60b71b52164304561064bd8b8, mode 0700), exact-source replacement of only sidebar opener v3 or earlier verified b062e12f... opener. Retains bounded startup/KDE requests and existing nonoverlapping command polls; adds one panel-change subscription, deduplicated events, 1.2-second delayed recovery while mirroring ON, max two automatic recovery requests per rolling minute, no periodic watchdog. Uses the exact native Settings switch only when already present/visible and explicitly OFF; never navigates to Settings. Existing visible panel verification and bounded retries retained. No changes to playback or remote bridge, KDE status remains disabled if already stopped. Node syntax and fixture tests passed native switch, duplicate events, rate limiting, OFF cancellation and panel restoration; installer fixture passed exact source checks, both recognized versions, idempotence and failed apply rollback. Actual Spotify behavior and fish execution remain unverified. This does not guarantee permanent protection if Spotify removes Spicetify injection, changes API, or repeatedly displaces the panel beyond rate limit; explicit Follow remains available. Do not reintroduce high-frequency monitoring.


### Live stability and deferred status issue — December 8, 2026

Owner reports the event-driven Listening Activity panel recovery configuration appears stable and all KDE Connect commands now work, including status updates mostly. Remaining issue: turning mirroring OFF is not reflected in the KDE status indicator. Owner explicitly assigns that issue low priority. Preserve the currently working configuration; do not change playback, panel recovery, or reintroduce high-frequency continuous monitoring merely to correct the status label. The owner's live results support the continuous-monitoring hypothesis but do not prove a unique crash cause. Exact current KDE status service activation state has not been verified. Defer OFF-label debugging until needed; distinguish displayed status from actual mirroring state.


### Active-listening-only takeover requirement — December 8, 2026

Owner requests that selecting/following a person who is not actively playing music must leave the follower's existing music undisturbed until the source starts actively listening. Keep mirroring armed while source inactive or activity unknown; no automatic pause or playback takeover from stale last-played tracks. Preserve the currently stable event-driven panel recovery, serialized playback, and working KDE commands. Inspected actual December 7 stability installer payload: panel scanner captures track links and raw row text, but its change signature excludes raw text/activity state; URI adapter forwards no active-listening field, and playback may immediately select the latest visible URI when enabled. Before implementation, verify a reliable active-vs-last-played marker in actual Spotify friend rows. Proposed minimal design: derive tri-state active/inactive/unknown from existing panel scan, include the normalized state (not changing elapsed-time text) in its change signature, propagate through URI adapter, and gate automatic playback on positive activity; allow inactive-to-active transition even when URI is unchanged, cancel pending automatic requests when source becomes inactive/unknown, leave explicit local/remote transport semantics intact. No additional polling, timers, global DOM observers, or forced pause. Exact real-time activity marker not established; no installed code changed in this review.


### Optional first-active-listener mode — December 8, 2026

Owner refines active-listening requirement: make this an optional "Active Listening Only" mode, automatically selecting the first actively listening friend in Spotify's Listening Activity list. Preserve named-friend mode and current stable configuration. Proposed deterministic top-to-bottom selection on acquisition, retain current active friend until they become inactive to avoid switching on feed reorder (implementation recommendation, not separately approved); if nobody is positively active, stay armed and leave local playback untouched. No new timers or monitoring; extend existing 1500 ms panel scan's change-only signature with normalized activity state and necessary source order. Exact active marker in current Spotify version not yet verified; source evidence requested before installing. No runtime changes in this turn.


### Linux optional Auto Select implementation — December 8, 2026

Owner approved implementing Active Listening Only — Auto Select on Linux first. Delivered `update-track-mirror-active-listening.fish`, SHA-256 `aae38d6590923b305ad068e69239be8d4bff82a4a5caaf8b5fc4003b67daadb7`, mode 0700. Reconstructed exact three stable extension sources from Dec 7 installer; hashes match Dec 8 desktop diagnostics. Adds activity state and source identity to existing 1500 ms scan and change signature, preserves panel order, adds optional selector choice, selects first positive active friend then retains that source until inactive/unknown, cancels pending retries on handover, and does nothing to local playback when no active source. Named-friend behavior unchanged. Activity classifier uses published Spicetify CSS mappings for BuddyFeed name/timestamp area and playback icon or explicit current-playing label, rejects elapsed time and interactive Play buttons; actual installed Spotify marker semantics/markup not yet verified, unknown fails closed. No added timers or polling, no changes to sidebar, remote bridge, KDE commands, or external service. Existing named remote commands select named mode; auto mode selected through desktop UI, existing server startup command replay may override saved mode. An already-issued Spotify playback operation cannot be undone. Node syntax and synthetic tests passed initial wait, acquisition, reordering, handover, same-URI reactivation, Pause/Play, OFF, named follow, marker classifier; installer fixture passed exact preflight, idempotence, incompatible version refusal and file rollback. Fish interpreter and live Spotify unavailable. Repository metadata separately confirmed public; connector does not expose fork count or useful commit author metadata, so no verified outside contribution/fork count.


### Selected-mode persistence and generic defaults — December 8, 2026

Owner reports Amanda always chosen at restart and requires last mode retained, plus no personal hard-coded friend defaults in general installations. Inspected actual active-listening and stability installer payloads: selected mode already stored under track-mirror:target-friend, but playback had Amanda fallback and bridge reset follow cursor to zero on each renderer reload and retrieved latest command even if already acknowledged. Produced update-track-mirror-mode-persistence.fish (SHA-256 dce5dac24fdb740cbfa8273ac51f17a53d7c0887b97f2049b2fa106854a08790, mode 0700). Only replaces exact prior active-mode playback and stability remote bridge. Fresh local install defaults to Auto Select with mirroring OFF; saved friend/mode and enabled state retained. Bridge initializes per server instance from acknowledged follow sequence in existing state endpoint and a matching locally persisted applied-command cursor, skips replay of acknowledged commands and accepts new commands; no new polling or timers, one extra state fetch on instance initialization. Node tests passed fresh default, mode/name and ON/OFF reload, acknowledged command skip, new command, local cursor restart, server reset, previous auto-select/playback behavior and marker fixtures. Installer fixture passed exact replacement, rollback, repeat and mismatch refusal; fish interpreter and actual Spotify restart untested. User should select preferred mode once after install; if old selection already saved as Amanda, it will not silently infer another choice. Existing personal KDE commands unchanged; personal resume helper retains its older last-target fallback if server has no selection (not used by ordinary restart), so generic distribution must not ship personal helper defaults. Legacy public main playback source separately removed Amanda default and stopped replacing saved selection if temporarily absent, commit 0a98505c2576c31f8de1036eb33b5e555e2f646d. New Linux Auto Select installer runtime remains separate from legacy main source; full generic packaging audit still needed. Actual reason for repeated Amanda selection on live desktop remains unconfirmed.


### Mandatory continuous human-contribution provenance — December 8, 2026

Owner explicitly reiterates that human-made decisions must be recorded throughout development, without gaps. Verbatim: “please make sure to do so from now on without any gaps”. Audit identified lag in the dedicated `docs/DEVELOPMENT_HISTORY.md` and `DEVELOPMENT_TRANSCRIPT.md` compared with dated current-state commits. Retrospective supplements prepared; preserve earlier history and label reconstructions. For every material human decision, instruction, approval, correction or design preference, update the dedicated authorship history and chronological transcript alongside this current state. Verify successful writes before claiming completion; disclose failures or gaps and explicitly recover them. Distinguish human decisions, AI suggestions/implementation and live owner testing; no blanket human-authorship or copyright claim. No runtime code changed.


### Reusable dynamic KDE command test harness — December 8, 2026

Owner asked whether KDE Follow commands dynamically reflect follow-server data and approved staged simulation/live tests. Actual status helper has static personal follow actions; current bridge publishes deduplicated name strings, not unique account identities or activity flags. AI proposed and created a safe test harness, not a production rollout. Files saved in private ChatGPT Library: `/Track Mirror/test-track-mirror-kde-dynamic.fish` (SHA-256 a9b81049d270f791915866c4c4466401aa6950ec24ff0cc8fdc7cb343b1f6657, mode 0700) and `/Track Mirror/track-mirror-kde-dynamic-test.py` (SHA-256 db69df4c349d56744e0d8b3202422b3c5182624f21f0e22d719f7ee1ad94d250). Default preview runs nine isolated tests and one loopback GET; explicit phone-a, phone-b, phone-live and phone-clear add/update/remove only namespaced no-op test rows in one existing Track Mirror device's KDE config, with backup, Qt roundtrip verification, existing lock and refresh only on changes. Empty/offline data preserves existing test rows; conflicting duplicates excluded when visible; cannot disambiguate upstream-deduplicated names. All nine tests passed, including stable IDs, reload, Unicode/shell quoting, collisions, unrelated commands; temporary filesystem integration passed five stage invocations with exactly three mock refresh signals. Wrapper payload verified, fish unavailable. No live phone validation, playback commands, source modifications, new background services or automatic dynamic production refresh. Next validate A/B/live/clear on phone, then design event-driven real Follow command integration without disturbing stable mirroring.

### Permanent KDE Auto Select shortcut — December 8, 2026

Owner reports that phone-clear removed Active Listening from KDE Connect. Actual harness confirms intentional removal of test-only no-op row. Delivered update-track-mirror-kde-auto.fish (SHA-256 b4a591d52f6c5b41157a7b4bac30c6122fdb007b5be76937bf793b35dcaff4e0, mode 0700). Adds permanent Auto Select command with distinct stable UUID and a single follow-auto dispatch case in existing KDE control helper, using the exact mode sentinel. Preflight verifies known playback/bridge hashes and enabled extensions, one existing KDE device, helper structure and shell syntax. Shared lock, backups, atomic writes and rollback on write failure. Tests passed actual dispatch with stub follow, fixture install/repeat, preservation of other commands and permanent row after test cleanup, rollback. No extra monitoring, status service, Spotify source modifications or restart needed. Existing status service does not recognize new direct helper action for confirmation, so no guaranteed phone acknowledgment; live behavior and fish interpreter untested. Dynamic production friend commands not yet implemented.

### Second paired phone command-set replication — December 8, 2026

Owner requested the same KDE Connect commands on a newly paired phone and approved one-command desktop setup. Delivered update-track-mirror-kde-new-phone.fish (SHA-256 106557c9872378994112ea9ecb13380d021fbaa073026b1ccafc346724bd59ca, mode 0700). Uses trusted_devices, existing Qt command parser, known helper executable/action matching, excludes test and unrelated commands, preserves existing destination unrelated commands and stable IDs where possible, retargets device-specific confirmation wrappers and appends target to existing status-device registry when applicable. Uses existing lock, atomic writes, backups and rollback. Auto-selects sole eligible source/target, prompts if ambiguous; optional --source, --target, --dry-run. Six fixture tests passed and payload verified. Does not start/enable/stop any services or change source device, Spotify, playback, polling or extensions. Actual phone/KDE and fish execution untested. Both devices control same desktop session; existing status-service state and limitations unchanged. Future dynamic production friend-list updates still pending.

### Selectable phone deployment scope — December 8, 2026

Owner confirmed previous second-phone installer works on the real phone and required choice of all phones or one phone. Delivered update-track-mirror-kde-phones.fish (SHA-256 5439bee296f0754c995690dab301a13360937aa90de4b95f1014dea8f9c12878, mode 0700), extending verified prior copier. Menu lists trusted devices, 0 selects all listed, otherwise named single device; --all, --target, --source and --dry-run supported. Equivalent complete source sets auto-select deterministically; differing equally complete sources prompt. Preflight all selected targets, preserve source/unrelated/additional destination commands, retarget confirmations, update existing status registry, backups and rollback across destinations, refresh changed devices only. No restart/services/polling. Ten fixture tests passed; live new updater and fish execution not verified. Trusted pairing list lacks reliable phone-only classification, so All includes every listed trusted paired device and user must review names. Singular selection does not revoke other phones' existing commands; no automatic future pairing provisioning. Source, tests and standalone updater saved in private Library /Track Mirror. Public unified packaging integration and dynamic production friend generation remain pending.

### Desktop regression after all-phone deployment — December 9, 2026

Owner reports Track Mirror removed from base computer after running All Phones updater. Exact installer decoded and inspected; only KDE configs/status registry plus lock/backups written, with D-Bus refresh; no direct Spotify or desktop launcher modification. Live report accepted, causation unverified; whether in-Spotify control or application launcher is absent not yet known. Prior latest desktop hashes: friend-activity 90980be8bbda5fe812507f0ad8206854265ea78dc586214b73bf9db1d4463551, dom-uri-probe 7e1b0cfaf4cc0cde3c2dfa0139326e74af07f419e5b2361376a884e5e909bd03, playback aa7bedf995713fb700ae2bfaf610808aec497e0ec7acdbbe44ce1333372dd918, bridge b58859c5621dba58fe0cf159d150ba3b965fcac55c17650cefba463a7c855e39. Suggested targeted spicetify apply and verified canonical launcher path ~/.local/bin/track-mirror, no full reinstall or phone changes. Recovery not yet verified. Preserve phone settings; obtain current extension/config/launcher evidence if reapply fails.

### December 9, 2026 — Owner-supplied Spicetify diagnostic

Owner ran `spicetify apply` and supplied output: Spicetify v2.46.2, update offered v2.46.7, `Spotify version and backup version are mismatched`, `Spotify client is in stock state`, and recommendation `spicetify backup apply`. This human-performed diagnostic establishes the unpatched client and backup mismatch, consistent with a Spotify update but not proof of its timing or cause. AI recommended closing Spotify and running `spicetify backup apply` before normal Track Mirror launch, deferring Spicetify upgrade to avoid additional variables. No runtime changes performed by assistant; recovery pending owner verification.

### Automatic startup recovery — December 9, 2026

Owner confirmed Track Mirror returned after manual backup/apply and approved automatic launcher recovery. Delivered update-track-mirror-startup-recovery.fish (SHA-256 e73c7963a5bd476313996fc060ddf1af2489fff87755e78e934528d97991b847, mode 0700); candidate launcher SHA-256 3115ad06223e5d8b900888f45e534b0f6f18aa8674b146dc5f2ffa0273408c4a. Installer updates only ~/.local/bin/track-mirror, preserves recognized existing prefix and remote-server setup, dated backup, lock, atomic write, bash syntax verification, dry run and guarded rollback. Launch-time normal spotify-launcher --no-exec, read-only injection verification, stock backup apply --no-restart or recognized incomplete injection apply --no-restart once, verification, --skip-update launch. No modification while Spotify is detected running; update failure allows only healthy verified installation; unknown layout or failed repair aborts Track Mirror launch rather than retrying. Logs under ${XDG_STATE_HOME:-$HOME/.local/state}/track-mirror/startup-recovery.log. Existing normal Spotify shortcut unchanged; KDE Start/Restart uses launcher when available. Eleven simulated launch and five installer checks passed; fish and live Spotify unavailable, actual update/prefs-version timing, runtime compatibility and injection layout not proven; no protection against externally launched Spotify during tiny race window. No automatic Spicetify upgrade, monitor, service, phone or extension changes. Source candidate committed separately at scripts/track-mirror-launch-recovery.sh (4ead21c4f0b8202cd620a6dd0cf91e942a94cac0), verified exact text; legacy main default unchanged pending live test. Four artifacts saved in private Library. Manual recovery confirmed, automatic recovery not yet verified.

### Startup recovery installer v2 — December 9, 2026

Owner's transcript confirms second phone copied 11 commands and first Spicetify backup/apply succeeded. Startup recovery v1 rejected ~/.local/bin/track-mirror because it was not an existing owner-owned regular file; exact type/ownership unknown. Repeated backup apply warned; advised no further backup/restore. Owner approved correction. New update-track-mirror-startup-recovery-v2.fish SHA-256 22fd0d20e8deeb416308edab7101b8a22d2d3f9b07ff2ab7f222add0a39b61c1 mode 0700, retains exact recovery launcher candidate. Creates canonical launcher when missing, recognizes owner-owned existing launcher symlink and atomically replaces only link, never target; refuses broken/unrelated/non-owner targets. Records original kind, content and target for guarded rollback, retains v1 backup compatibility. Eight nonroot fixture tests passed (missing, regular, link, broken/unrelated link, unrelated file, rollback guard, old backup), all eleven existing launch tests rerun passed; wrapper payload equality, Python compile and Bash syntax checked. Fish/live runtime not tested. Installer and sources saved in private Library. No changes to Spotify, KDE configs or desktop application entry; launch via canonical path and verify actual startup. If preflight refuses again inspect exact ls output rather than sudo or forced overwrite.

### Remote confirmation conflict — December 9, 2026

Owner reports “Track Mirror request not confirmed superceded by another request” messages. Actual prior KDE status helper checks live command_id > wanted and raises before checking acknowledgment/state. Server has a latest-command slot; two phones share one desktop session. Cause not established: genuinely newer follow/stop request, duplicate dispatch or confirmation timing are possibilities. Prior control suppresses 8766 panel request output; confirmation parses last command_id from stdout. Request short read-only loopback state trace while tapping one command once on one phone, with other phone idle. No code changes, service changes, or new persistent monitoring. Preserve latest-command semantics and genuine conflict reporting; diagnose before altering stable mirroring.

### December 9, 2026 — Remote control failure confirmed by owner

Owner is away from desktop and confirms the selected friend is not actually followed when the superseded-request warning appears (verbatim response to whether mirroring works despite warning: “No it does not”). This establishes a functional failure as reported by owner, not merely notification wording. Actual command sequence and renderer state remain unavailable. Investigate follow-server command sequencing, duplicate dispatch and persisted command cursor/acknowledgment behavior; do not presume any specific cause or suppress warnings. No changes made. Desktop diagnostic deferred until access is available.

### December 9, 2026 — Auto Select live failure reported

Owner reports verbatim: “And auto select did not work”. This is a negative live-use result, not a successful validation of Active Listening Only. Owner previously confirmed remote Follow requests fail with superseded-request warnings and is away from the desktop. It remains unknown whether Auto Select was attempted through KDE Connect or the desktop selector, whether the mode was successfully selected, and whether any source was positively active. Distinguish remote dispatch/acknowledgment failure from activity-marker classification and selection failure; test desktop Auto Select independently with a known active friend before modifying the classifier. No software changes made; retain existing stable configuration and prioritize reliable control. Synthetic tests do not establish live compatibility.

### December 9, 2026 — Crash reported following remote-control and Auto Select failures

Owner reports verbatim “yes it crashed” and confirms being at the server. This adds an owner-observed crash to the previously reported remote-control and Auto Select failures. Exact process/renderer symptoms, timing and cause are unverified. AI requested one read-only fish diagnostic capturing localhost state, Spotify processes, configured extensions, existing KDE status service activation and startup recovery log before restarting. No runtime changes or rollback executed. Prioritize isolating crash and recovering the last working desktop configuration while preserving phone command files. No claim of causal link to any individual updater.

### December 9, 2026 — Owner-supplied partial crash diagnostic

Owner supplied diagnostic tail: KDE status service `inactive`; startup recovery log records normal spotify-launcher --no-exec update checks at 18:52:23, 18:52:35, 18:52:45 EST, each reporting no update needed and all enabled Track Mirror extensions injected. No recovery/patch operation appears in the supplied lines. Three prelaunch checks within 22 seconds are observed, not proof of three successful Spotify launches or of crash causation. Earlier sections (follow-server state, process list, enabled extension names) were not supplied. AI requested a shorter read-only diagnostic for these missing sections before altering runtime. No software changes. Owner's observed test evidence preserved; exact cause remains unknown.

### December 9, 2026 — Diagnostic interpretation corrected by owner

Owner clarifies verbatim: “but I stopped it before running the commands”. The diagnostic was taken after deliberate Spotify shutdown, not during the failure. Absence of Spotify processes would therefore be expected and cannot establish crash behavior. AI recommends launching through the installed recovery launcher, initially without phone commands, to isolate desktop stability before remote and Auto Select testing. No runtime changes made; crash cause remains unknown.

### December 9, 2026 — Owner clarifies intentional shutdown; server acknowledgment evidence

Owner clarified that Spotify was deliberately stopped before collecting diagnostics. Thus absent Spotify processes and desktop_online=false are expected, not evidence of a crash at the time of capture. Owner supplied live state: command_id=67, follow_ack=67, server and last reported desktop selected mode Active Listening Only — Auto Select, both enabled, playback playing=false and status Auto: waiting for an active listener; transport_id=transport_ack=15, transport_error=null. All five expected extensions registered. Earlier KDE status service inactive and recovery log showed no update/repair. Latest request was acknowledged according to retained server state, which does not establish that earlier remote requests succeeded or any source was active. Actual Auto Select classifier, crash cause and earlier superseded requests remain unresolved. AI recommended normal canonical launcher startup and desktop mirroring OFF for stability isolation, then separate named/auto tests. No runtime modification. Owner's manual shutdown and diagnostic contribution recorded.

### December 9, 2026 — Initial mirroring-OFF stability test

Following the requested normal desktop startup with mirroring OFF, owner reports verbatim: “seems stable this way”. This is a preliminary human live observation, not proof of long-term stability or a unique crash cause. AI recommends testing ordinary named-friend mirroring directly on desktop next, without phone commands or Auto Select, to isolate playback from remote dispatch and automatic activity classification. No software or service changes made. Await live results.

### December 9, 2026 — Active source unavailable during live testing

Owner reports verbatim: “nobody is on to test this in that way”. Live named-friend track-change validation is blocked by lack of an active source. AI proposed testing Auto Select idle stability and noninterference, remote Auto Select/Stop state changes, and restart selection persistence independently; these do not validate actual active-source playback or handover. No runtime changes. A dedicated test account is a suggestion, not an owner decision.

### December 9, 2026 — Successful remote switching retest

Owner reports verbatim: “changed back and forth with the remote without problems”. This is positive human live-test evidence after restarting and isolating mirroring, with no active friend available. Remote mode switching appears functional again; exact commands, acknowledgment values and duration are not supplied. Earlier superseded-request warnings and crash remain unexplained; no permanent fix claimed. AI recommends idle Auto Select noninterference test with owner playing own music; active-source acquisition/handover and long-term stability remain unverified. No software or service changes made.

### December 9, 2026 — Crash recurs after successful remote retest

Owner reports verbatim: “just crashed 2 seconds ago”. This establishes recurrence after preliminary OFF stability and successful remote switching, not a confirmed causal link to Auto Select, a remote command or any particular extension. AI requested immediate read-only process, localhost state, recent user-journal and coredump diagnostics before restart, to capture the actual failed state. Prioritize isolation and potential rollback to the last owner-reported stable desktop configuration; preserve phone configurations and keep continuous monitoring disabled. No runtime changes made. Crash mechanism and active mode at failure remain unverified.

### December 9, 2026 — Live audio continues during desktop heartbeat failure

Owner supplied crash-time diagnostics: eight Spotify processes alive with elapsed time approximately 13 minutes; server command_id and follow_ack both 74; Auto Select enabled, last reported status waiting for active listener, playing=true, transport_id and ack both 17, desktop_online=false; no user journal files or coredumps found in queried interval. Owner then clarified verbatim: “its still playing”. This is human-observed continuing audio, not a full Spotify process termination. Stalled heartbeat may reflect renderer/JavaScript integration failure or communication failure; actual UI responsiveness and causal role of Auto Select remain unknown. AI asked whether Spotify controls remain responsive while audio continues, before stopping or modifying it. Earlier recommendation to consider rollback is conditional on further isolation. No runtime changes made.

### December 9, 2026 — Renderer failure and owner-approved targeted rollback

Owner confirmed continuing audio with “black unresponsive screen” and “ui is gone”, then approved targeted rollback (“ok”). This is live evidence of graphical-interface failure while audio survives, not proof of a particular renderer bug or GPU cause. AI produced update-track-mirror-rollback-auto.fish (SHA-256 c6c9ef5427fd9acd59e62b31fd3f199d0dfdc4787aed82c32044d963283f382e, mode 0700), restoring exact December 7 stability scanner, URI adapter, playback and remote bridge from prior installer payloads. Preflight accepts only recognized stable/active/persistence file hashes and enabled configuration; backs up affected files, stops only current user's Spotify processes, applies without restart; restores original source files and attempts reapply on failure. Five mocked fixture tests passed (restore and idempotence, dry run, unrecognized version, failed apply recovery, embedded payload equality). Real Spotify and fish execution untested. Existing sidebar opener, launcher and KDE phone configurations left unchanged. Auto Select temporarily unsupported; old remote replay behavior returns, so avoid Auto Select shortcut and select named friend or OFF after relaunch. No live rollback or stability success claimed. No cause proven; use as isolation test before reinstating features.

### December 9, 2026 — Crash recurrence after requested rollback

Owner reports verbatim: “nope, crashed” after delivery of the targeted pre-Auto-Select rollback. Installation output and exact runtime hashes were not supplied, so successful rollback is not independently established. Earlier black unresponsive UI with continuing audio and stopped heartbeat remains the relevant observed symptom; the latest failure's exact symptoms are not separately confirmed. AI proposed a temporary Spotify hardware-acceleration-disabled launch as an isolation test, retaining Track Mirror and phone configurations. No permanent graphics change, feature patch, or service change. If the rollback was applied correctly, Auto Select alone cannot explain recurrence; GPU/Chromium and older extension paths remain possible. Check actual launched arguments and compare stock Spotify if failure recurs. No cause or fix claimed.

### December 12, 2026 — GPU isolation launch argument diagnostic

Owner supplied terminal output: `~/.local/bin/track-mirror --disable-gpu` rejected by spotify-launcher as unexpected argument; `~/.local/bin/track-mirror -- --disable-gpu` launched Spotify with an appindicator deprecation warning. Actual GPU flag delivery is not established by launch success (launcher positional argument is URI); requested `pgrep -a spotify | grep -- --disable-gpu` to verify. Upstream spotify-launcher documentation identifies `[spotify] extra_arguments` in user/system configuration as supported executable argument mechanism (https://docs.rs/crate/spotify-launcher/0.6.6). No runtime modification by assistant, no confirmed GPU isolation result or fix. Owner's live diagnostic preserved; if flag absent, use per-user configuration without overwriting existing settings or changing system files.

### December 12, 2026 — GPU argument verified as URI, not graphics flag

Owner ran the requested process check and supplied live output showing Spotify invoked with `--uri=--disable-gpu`. Thus the previous positional-argument launch did not deliver the intended standalone GPU option; no valid GPU-disabled comparison has yet occurred. Upstream spotify-launcher 0.6.6 documentation confirms `[spotify] extra_arguments` and user configuration precedence (`https://docs.rs/crate/spotify-launcher/latest`). AI recommends copying existing system configuration to user configuration only if absent, preserving existing extra arguments, adding `--disable-gpu`, then restarting normally and verifying standalone flag. No code, service, extension or system configuration changes performed by assistant. Owner's diagnostic contribution recorded; crash cause remains unresolved.

### December 12, 2026 — Owner preference for GPU-independent operation

Owner stated verbatim: “pretty sure leaving the gpu out of it would be the right way to run the app anyway”. This records the owner's human-originated preference for GPU-independent operation. AI distinguishes Track Mirror metadata/control logic, which does not require GPU compute, from Spotify's graphical rendering and any future UI framework requirements. AI recommends software rendering as a preferred Linux launch configuration only after a successful live comparison, keeping hardware acceleration optional; that conditional default is an AI recommendation, not an explicit owner approval. GPU-disabled startup and stability remain unverified. No code or configuration changes in this turn.

### December 12, 2026 — Owner verifies GPU-disabled Spotify launch

Owner supplied live process output confirming standalone `--disable-gpu` on the main Spotify process and `--disable-gpu-compositing` on the renderer, with Spotify 1.3.12.2781, Chromium 156.0.8078.80 and ozone-platform=x11. This verifies delivery of the intended graphics flags, unlike the prior URI argument. Owner performed the user-level configuration and restart. AI recommends normal use without further configuration changes to isolate this variable; earlier freeze was observed after approximately 13 minutes of process uptime. Long-term stability, exact graphics failure cause and Auto Select reinstatement remain unverified. No new code or service changes.

### GPU-disabled default in Linux installation — December 12, 2026

Owner explicitly requested GPU disabling in installation routine. Implemented scripts/configure_spotify_gpu.py (a7f95b9f08b905aacece4b6afe0823a4433cd0f3), tests (e42de3608b8671830ec960881c022545ebe36b40), main installer integration (205589d2c3f8307ebae7cb695a11589b5c6a9d01), desktop launcher installer integration (bef8d9b7ecae32f1d7129981eb2676d0f3495a7b), README (fc9aebb470632d328bd31eabd134033e20ed9b02). Default only for spotify-launcher presence; uses XDG user config, inherits /etc config if absent, prepends standalone --disable-gpu preserving existing args and parsed settings, refuses unsafe layout/conflict/symlink, backs up existing config or records absence, atomic write; no-op if already configured. --keep-gpu-settings opt-out leaves settings unchanged, does not re-enable GPU. Python >=3.11. Eleven helper tests passed; exact helper/tests and installer source commits verified by read-back. Full installers and actual live GPU-disabled longevity not tested. This is a user-wide spotify-launcher setting; separate graphics config may remain on later unrelated installer failure. No changes to installed desktop or phone configuration by this turn, no restart or GPU-related service. User's currently verified configuration needs no action. No change to rollback status or stability-first priority.

### December 12, 2026 — Personal fallback reintroduced by stability rollback

Owner asked whether current testing is hard-coded to Amanda or detected dynamically. AI inspected the actual December 7 stability and rollback-auto installer payloads and verified both include `let selectedFriend=localStorage.getItem(TARGET_KEY)||'Amanda';`. Thus the rollback restores a personal fallback if no saved selection exists, although friend discovery remains dynamic and saved selection takes precedence at initialization. GPU configuration tests are independent of friend names. The public legacy main playback source had separately removed this fallback on December 8; the rollback is not that source. Exact installed desktop version and current selection not verified in this turn. Preserve owner's prior generic-distribution requirement; remove fallback when safe to change runtime again. No runtime changes.

### December 12, 2026 — Continued stability reported with GPU acceleration disabled

Owner reports verbatim: “we are still good” following the verified GPU-disabled Spotify launch. This is positive human live-test evidence of continued apparent stability; exact elapsed duration and workload were not supplied. The result supports further testing of software rendering but does not establish a unique cause or permanent resolution. AI recommends keeping configuration unchanged for now, then restoring mode persistence and Auto Select separately, with dynamic KDE friend commands still pending. No runtime changes made and no new owner approval of feature reinstatement inferred.

### December 12, 2026 — Owner-directed combined feature test with GPU rendering disabled

Owner expressly directed: “lets add in the rest of the functionality and test not one by one” and “do it lets test everything w/ gpu rendering off”. This is the human-originated decision to reinstate and test the existing features together rather than sequentially. AI delivered update-track-mirror-full-test.fish, SHA-256 cd9f5ab7289ee888885e7a85616b1a8c949fa8fc34198b5eb8b3d2a3c0687ea4, mode 0700. Restores exact earlier Auto Select scanner/URI adapter and mode-persistence playback/bridge in one guarded transaction, checking GPU-disabled user configuration, accepting recognized extension hashes, backing up, stopping Spotify and applying once, restoring original files on failure. Existing sidebar, startup launcher and phone configurations unchanged by main install. Optional --sync-phones generates functional separately labeled [TM Live] Follow commands from one fresh localhost state read on both configured trusted phones, preserving existing commands and empty/offline data, with backups and multi-device rollback; on-demand only, not automatic refresh. Server exposes deduplicated names, not unique IDs; generated commands have no confirmation wrapper. Seven fixture tests passed, rerun and SHA verified; JS syntax checks previously passed. Actual Spotify, fish, phone behavior and active-marker recognition still require live testing. Continuous KDE status monitor remains off. Combined testing cannot identify a single causal feature if freezing returns. No claim of live installation or stability. Existing rollback-auto installer applies to restored extensions, not optional phone sync.

### December 12, 2026 — Owner reports action completion error during combined test

Owner reports verbatim: “getting action couldn't be completed error”. The location of the message (KDE Connect, download interface, or another action), command affected, and installation/synchronization success are not yet established. AI reopened the exact combined-test installer and prior KDE helper, verified that generated [TM Live] Follow rows invoke the existing helper with a newly installed follow-live-name action; this is a possible diagnostic boundary, not an identified cause. Asked which interface and command produced the error, and advised retaining GPU-disabled configuration without rollback pending evidence. No code or configuration changes.

### December 12, 2026 — Owner reiterates automatic playback on active-source acquisition

Owner reports verbatim: “\"active listening\" does not start play” and “it should”. Human requirement: Auto Select must automatically start the follower's playback on positive active-source acquisition, even when local Spotify is initially paused, without interrupting existing playback when no source is active. Explicit remote Pause/hold remains distinct from ordinary initially paused playback. Inspected restored exact scanner, URI adapter, playback and bridge: playback already schedules playUri or explicit resume on a positive active source, subject to enabled/hold state; scanner depends on version-sensitive name/timestamp and playback icon selectors, which have not been validated against live Spotify 1.3.12.2781. Owner's report is negative live evidence; whether mode was enabled, source actually active, held state, classifier or playback invocation caused failure remains unverified. Request current read-only localhost state while an active friend is visibly listening; if status is waiting, inspect live friend-row markup before changing classifier. No code/config changes; keep GPU disabled and avoid extra monitoring. Do not infer permission to override explicit Pause.

### December 12, 2026 — Owner confirms Auto Select neither starts nor detects listeners

Owner reported verbatim: “It has to be manually started AND does not seem to pick up on whose listening both” and “ie it does nothing”. This clarifies two live symptoms, not evidence of independent root causes. Reopened actual combined installer payload and checked scanner, adapter and serialized player: automatic play is gated on activity==='active' plus a valid URI and friend ID; scanner requires version-sensitive status scope/class selectors, and existing pump attempts playUri and resume only after positive acquisition. Manual Play can resume unrelated local music when no source is identified. No live DOM evidence or current state received yet. AI produced read-only diagnose-track-mirror-active.fish collecting localhost state and bounded snippets from current local Spotify app bundle; Python compiled and no-install fallback executed in container, live source collection/fish untested. No changes to extensions, services, GPU configuration or playback. Next inspect actual status rendering evidence, then patch narrowly; if static evidence insufficient obtain live friend-row markup. Owner's automatic start and detection requirements remain unfulfilled.

### December 12, 2026 — Owner-approved continued work; native Buddy Feed activity detector candidate

Owner supplied local Spotify diagnostics (desktop_online=true, follow_ack=75) and reported “yeah that's a total failure to date”, then expressly authorized continued work in their absence and directed “ok , make it happen”. The diagnostic identifies native xpui-routes-buddy-feed.js code constructing a friend-row aria-label from e.isPlaying, with a timestamp-based fallback, and localized time.now in the active branch. This is owner-supplied local evidence, not proof of the full rendered label format. AI implemented a narrow candidate replacing only track-mirror-friend-activity.js, retaining existing 1500 ms scanner, exact URI adapter, playback engine, persisted mode, remote bridge, GPU-disabled config and phone settings. Native Buddy Feed grid/row accessibility labels take priority; positive delimiter-separated localized Now after masking linked friend/track/artist/context text; elapsed time takes precedence, ambiguous labels remain unknown or use existing exact legacy selectors. Full label format and actual live detection remain unverified. Installer checks installed native source marker, GPU config and exact scanner hash, prints local source excerpt for further evidence, requires Spotify closed, backs up and applies once, restores previous source on failure, supports --rollback and --dry-run. Delivered update-track-mirror-native-activity.fish SHA-256 61cd06dd6175ab8c144b1d0d048bb80e0eba1fdc6d66cfd55f3177b53a0443c6; scanner SHA-256 0ad02e121b40ce77f77cc38602c221c02fdd7976d22db94deaa3366d5bd0f453. Ten Node fixture checks passed including actual scanner-to-adapter-to-mock-player acquisition and same-track paused resume; eight mocked installer tests passed; JS syntax, Python compile and payload equality verified. Fish and live desktop unavailable. Installer, scanner, Python source and tests saved in private Library /Track Mirror. No runtime changes on owner's desktop, no claim of confirmed fix, no background work promised. Owner's design requirement for automatic first active listener acquisition and automatic playback remains standing. This implementation is AI-assisted; owner's diagnostic and instructions are human contributions.

### December 13, 2026 — Owner qualifies startup test: Amanda mode restored

Owner initially reported that restarting Spotify after playing other music with Active Listening enabled did not play the active listener, then clarified verbatim: “really when I brought it up it was on \"Amanda\" so we had no real test, but I suspect it just does not work”. The clarified observation is that Amanda mode appeared on reopening; the Auto Select startup playback test is inconclusive. Possible mode persistence/remote-state precedence problem, not yet a confirmed cause. Owner's standing requirement is to restore the actual last enabled mode and automatically acquire a positively active friend when Auto Select is enabled, irrespective of unrelated prior local playback. AI recommends checking mode immediately before and after restart, without changing code, GPU configuration, or phone commands; if mode stays Auto Select then test actual active acquisition. No successful live Auto Select startup test claimed.

### December 13, 2026 — Owner confirms mode persistence, playback still fails

Owner reports verbatim: “the mode persists, it just does not play anything”. This supersedes the tentative mode-persistence diagnosis: owner confirms persisted mode, but startup automatic playback remains unsuccessful. Reopened the exact full-test installer payload and native scanner candidate, and inspected the actual scanner, URI adapter, playback and remote bridge. Playback pump caps attempts at two for the same desired URI, leaving a possible startup recovery weakness; active detection/URI acquisition could instead be failing. Requested current localhost state and installed scanner SHA-256 to distinguish waiting for active listener, paused hold, unconfirmed playback and installed candidate version. The prior supplied diagnostic contains only the tail of server state and cannot establish the current status. No new runtime changes, no claim of resolved detection or playback, no changes to persistence or GPU settings. Owner's requirement remains automatic active-source acquisition and playback upon startup.

### December 14, 2026 — Owner reports renewed crash after combined feature reinstatement

Owner reports verbatim: “also it crashed”, following confirmation that mode persistence works but Auto Select does not initiate playback. Crash type, exact uptime, active extensions, and actual process arguments at failure have not yet been confirmed. Earlier GPU-disabled stability did not establish a permanent fix; the latest reported failure occurred in the subsequent combined-feature test sequence. AI requests read-only process arguments, localhost state, installed extension hashes, recent user journal and coredump information before restart, to distinguish a renderer hang from process exit and verify configuration. No runtime changes, no identified root cause, no assumption that the native detector candidate was installed. GPU-disabled operation remains the owner's preferred configuration.

### December 14, 2026 — Owner requires file-based diagnostic output

Owner explicitly directed: “stop giving me diagnostic commands that produce huge texts that I then have to copy in the terminal”. Standing project workflow requirement: redirect lengthy diagnostic stdout and stderr directly into a clearly named text file in ~/Downloads, print only a short confirmation, and ask the owner to attach the file instead of copying terminal output. Retain fish compatibility and one-click command copying. Revised read-only crash diagnostic writes ~/Downloads/track-mirror-diagnostic.txt; no desktop changes performed. This replaces the previous terminal-output diagnostic workflow.

### December 14, 2026 — Owner supplies file-based crash diagnostic

Owner attached track-mirror-diagnostic.txt in response to the revised file-based workflow. Evidence: Spotify main PID 626131 has standalone --disable-gpu, GPU subprocess has --use-gl=disabled; eight processes listed, no renderer listed. Spotify 1.3.12.2781/Chromium 156, server desktop_online=false, last reported Auto Select enabled with held=false, playing=false, status waiting for an active listener, follow_ack=75 and transport_ack=17. Last reported state is stale, not a live playback reading. Scanner hash 90980be8bbda5fe812507f0ad8206854265ea78dc586214b73bf9db1d4463551 is the older Auto Select scanner, not the native detector candidate 0ad02e121b40ce77f77cc38602c221c02fdd7976d22db94deaa3366d5bd0f453. The remaining four main extension hashes match combined-test versions; resolver file present but enabled state unknown. No user journal found. Coredump list shows historical SIGTRAPs and one retained 73.4M dump from Dec 12 20:18:14 PID 501523, not current PID 626131. AI recommends extracting textual coredump metadata/backtrace into a Downloads file, not uploading raw memory, before further feature changes. Current missing renderer is consistent with renderer failure, not proof of root cause or that Track Mirror caused it. No runtime changes made.

### December 14, 2026 — Owner supplies retained native crash stack

Owner attached track-mirror-crash-analysis.txt. Reviewed actual file: Dec 12 main Spotify PID/TID 501523, standalone --disable-gpu, SIGTRAP (5), SI_KERNEL, first stack frame libcef.so + 0x965c38d; most crashing-thread frames are unsymbolized libcef.so, followed by GLib main loop and Spotify executable frames. This establishes a native main-process crash on that date, separate from the later missing-renderer observation; Chromium fatal checks can generate SIGTRAP but the exact condition and trigger are unknown. No conclusion that Track Mirror, GPU driver or Wayland caused it. AI recommends a controlled unmodified Spotify test on the same installed version with GPU disabled: close Spotify, spicetify restore --no-restart, launch spotify-launcher --skip-update directly (not Track Mirror recovery launcher), keep friend panel open manually and log output to Downloads. Restore extensions after testing with spicetify backup apply --no-restart and normal Track Mirror startup. This is an AI-proposed reversible diagnostic, not yet performed/approved by owner. No desktop changes, no disclosure of raw core or host identifiers. File-based diagnostic workflow retained.

### December 14, 2026 — Owner reports apparent stock Spotify stability

Owner reports verbatim: “seems to work fine unmodified” following the proposed stock-client comparison. This is positive preliminary live evidence; duration, workload, and exact stock configuration not independently verified. AI recommends next comparing Spicetify with Track Mirror extensions disabled on the same Spotify version and GPU-disabled configuration, preserving source files, phone commands and saved preferences. This is diagnostic isolation, not a confirmed root cause or owner-approved feature removal. No runtime changes made by assistant.

### December 14, 2026 — Owner approves Spicetify-only isolation test

Owner responded “okay lets go” to proposed Spicetify-only test after reporting apparent stock-client stability. AI supplied fish-compatible commands backing up config-xpui.ini to config-xpui.ini.before-isolation (refuse overwrite), temporarily emptying extension/custom-app/theme selections and disabling theme injection, applying Spicetify and launching spotify-launcher --skip-update directly. Existing preprocessing and other settings remain unchanged. GPU-disabled launcher config, extensions on disk, phone commands and saved preferences are preserved. All long output goes to ~/Downloads/spicetify-isolation.txt. Restore command uses the saved config after restoring stock files, reapplies and starts normal Track Mirror. Source documentation checked: https://spicetify.app/docs/cli/commands and Spicetify config reference. Actual execution and stability not yet verified; no remote desktop changes performed. Test is intended to distinguish the Spicetify layer from extension code.

### December 15, 2026 — Owner confirms overnight Spicetify-only stability

Owner reports verbatim: “Spicetify alone is very stable, did an overnight test”. This is stronger live comparison evidence than the previous short stock-client test. Under the previously prescribed GPU-disabled isolation configuration, Spicetify alone reportedly remained stable overnight; full Track Mirror had crashed. Exact elapsed duration and configuration were not independently measured. Track Mirror extensions or their interaction with Spotify are now the primary suspects, not a proven individual cause. AI proposes an audit of combined timers, listeners, panel management, remote requests and resource accumulation, with coordinated event-driven architecture as a possible remedy while preserving requested functionality. This is a proposed engineering approach, not an owner-approved rewrite. No desktop or code changes made. Preserve the working isolation configuration and file-based diagnostic workflow.

### December 15, 2026 — Owner requests upstream known-bug review

Owner asked “Did you check known bugs in Spicetify and Spotify?” AI performed targeted upstream release/issue review against Spotify 1.3.12.2781, Chromium 156, last verified Spicetify 2.46.2, GPU disabled and historical SIGTRAP in libcef. Official releases https://github.com/spicetify/cli/releases list Linux support through 1.3.4 for 2.46.2/2.46.3 and through 1.3.8 for latest stable 2.46.7 (Nov 12). 1.3.12 exceeds published range, not proof of incompatibility or cause. 2.46.3 fixes webpack startup race, injection and sidebar mappings; 2.46.5 adds class mappings and webpack proxy/menu fixes. Related reports https://github.com/spicetify/cli/issues/3711 (older CachyOS SIGSEGV, maintainer said fixed in 2.42.11), https://github.com/spicetify/cli/issues/4034 (empty extension injection), https://github.com/spicetify/cli/issues/4038 (blank content), https://github.com/spicetify/cli/issues/4091 (1.3.12 artist discography loading, not crash; maintainer cautions modification can trigger Spotify bug), https://community.spotify.com/forum/en/discussion/comment/7559706 (Canvas-related SIGSEGV on older Linux Spotify). No exact matching confirmed SIGTRAP root cause or upstream fix found. Overnight isolated stability does not rule out extension API compatibility defects. AI recommends verifying installed Spicetify version before changes; prefer supported version pair or carefully controlled upgrade when supported, preserving stable baseline and all source/preferences. No code, installation, downgrade or configuration changes made. Earlier conclusion attributing suspicion to extensions refined to include upstream interaction.

### December 15, 2026 — Owner verifies installed Spicetify version

Owner responded `2.46.2` to the installed-version check. This confirms the current installed version is behind stable 2.46.7; official releases still list Linux Spotify compatibility only through 1.3.8 for 2.46.7, below installed 1.3.12.2781. AI recommends identifying executable ownership and installation method before upgrading, since the official CLI upgrade is intended only for script-based installations. Preserve overnight-stable isolation configuration and its original-config backup; no upgrade, downgrade, code or desktop changes performed. Version gap is a possible contributor, not proven cause. Sources: https://github.com/spicetify/cli/releases and https://spicetify.app/docs/cli/commands.

### December 15, 2026 — Owner reports completing Spicetify upgrade

Owner previously reminded AI to consult the established installation history rather than ask again; AI stated that Spicetify was installed using the official script and recommended `spicetify upgrade`. Owner now reports “done”. Completion is owner-reported, resulting version and upgrade output not yet verified. AI supplied a combined restoration/test command that logs installed version, checks Spotify closed and existing isolation backup, saves current upgraded isolation config, restores stock files, copies original pre-isolation configuration, reapplies Spicetify and launches Spotify directly with --skip-update. Existing Track Mirror extensions, GPU-disabled settings and phone configuration unchanged by the proposed test. Long output redirected to ~/Downloads/track-mirror-upgrade-test.txt. Aim is to isolate the Spicetify upgrade as the new variable relative to the earlier full configuration, without installing the untested native activity detector. No desktop changes performed by AI; no claim of supported version pairing or stability yet.

### December 15, 2026 — Owner directs full-build testing followed by backward isolation

Owner stated verbatim: “fuckit just give me everything and we'll test backwards okay?” This is the owner's explicit decision to restore the full feature set and newer native activity detector together on the upgraded Spicetify, then isolate backward if needed rather than build up incrementally. AI recovered exact prior full-test and native-detector payloads and built update-track-mirror-all.fish (SHA-256 f0381687e004307e5ccba4420463997b191116655fa381cf6beee199635d028b, mode 0700). Retains previously implemented playback, URI adapter, bridge and sidebar opener; installs native scanner candidate; restores pre-isolation selection keys while preserving other upgraded configuration settings; checks GPU flag, closed Spotify, known extension hashes, and native bundle marker; backs up before stock restore and reapply, attempts recovery on failure. Existing phone/launcher configs preserved; on-demand --sync-phones remains available, not automatically run. --previous-detector reverts just scanner, --isolate clears extension/custom app/theme selections for Spicetify-only testing. Six mocked installer tests passed and four JS syntax checks and Python compilation passed; fish unavailable in container, no live Spotify or phone verification, native detector's actual label compatibility remains unverified. Continuous KDE status monitor intentionally remains off, not a restored feature. Suggested launch directly with --skip-update to hold Spotify version fixed, all lengthy output to Downloads. No desktop changes made by AI; upgraded version not independently confirmed. Combined test cannot independently attribute a subsequent crash to a single component.
