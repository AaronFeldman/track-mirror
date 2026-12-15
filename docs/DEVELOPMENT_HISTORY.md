# Development History

## Origin

Track Mirror began as an attempt to follow a friend's shared Spotify Listening Activity without starting a Jam. The desired behavior was to have one listener's Spotify session automatically follow another listener's currently playing tracks while preserving independent playback on the follower's own Spotify client.

## Proof-of-concept phase

The first working approach used the Spotify desktop client's Friend Activity panel on Linux. A local script (`~/.local/bin/follow-amanda`) combined desktop automation, image capture, OCR, and track-change detection to identify the selected friend's current track.

This phase demonstrated:

- Friend Activity could be observed continuously.
- Track changes could be detected in near real time.
- The detected song identity could be used as the basis for finding/playing the corresponding Spotify track.
- The experience is conceptually distinct from a Jam: the follower's own client performs playback.

## Product framing decisions

The project adopted the name **Track Mirror**.

The central design language was refined to describe the feature as **mirroring** rather than rebroadcasting. The project is intended to mirror track identity and playback state, not audio streams.

The repository owner specifically chose the architecture principle that the source listener's audio is never copied or relayed. The follower receives enough state to cause their own Spotify client to play the corresponding track.

## Architecture transition

OCR was accepted as a useful proof of concept but rejected as the preferred long-term architecture because it is fragile, screen-layout dependent, and awkward for general distribution.

The next direction became direct local Spotify-client integration, with Spicetify identified as a useful desktop integration path.

## Human-authored portability requirement

On October 22, 2026, the repository owner expressly directed that Track Mirror be designed with portability in mind across Linux, Windows 11, macOS, Android, and Apple mobile platforms. The current Linux/Spicetify implementation is therefore to be treated as one platform-specific adapter and test bed, not as the product's core architecture.

The repository owner's design requirement is that the core Track Mirror concepts remain platform-neutral: normalized source-listener state, track identity, playback state, timing/drift concepts, and mirroring logic should be separated from platform-specific source discovery, playback control, installation, filesystem paths, desktop automation, and UI integration.

This portability direction is a human product/architecture decision and should be preserved in the project record alongside other repository-owner decisions affecting the expressive structure, requirements, workflow, and design of Track Mirror.

## First successful live end-to-end mirroring test

On October 22, 2026, Track Mirror completed its first successful live end-to-end mirroring test without OCR and without using Spotify catalog search as the source of track identity.

The working path was:

1. The Spotify desktop client's **Listening activity** panel was detected in the rendered client DOM.
2. Track Mirror identified the selected friend, Amanda, and the visible track/artist text.
3. A nearby DOM probe discovered the exact embedded Spotify track URI (`spotify:track:...`) for the friend's activity row.
4. The playback layer was armed manually through the in-client mirroring control.
5. When Amanda's Listening Activity changed to a new track URI, Track Mirror detected the change and instructed the user's own Spotify client to play that URI.
6. The repository owner confirmed that the client switched tracks successfully.

This milestone is significant because it validates the core product behavior using metadata/state mirroring only: the source listener's audio was not copied, proxied, or rebroadcast. The follower's own Spotify client performed playback from the mirrored track identity.

A catalog-search approach was tested and abandoned for this path after Spotify returned HTTP 429 rate-limit responses. The successful architecture instead used the track URI already embedded in the local Spotify client DOM, avoiding OCR and avoiding repeated catalog searches.

## Selectable-friend control

After the first live test, the repository owner directed that the hard-coded Amanda target be replaced with a generic selectable-friend control. The playback extension was updated so the user can select among friends currently observed in Listening Activity, arm mirroring, and baseline the selected friend's current URI so stale activity is not immediately played.

This requirement is part of the repository owner's product design record rather than an implementation detail tied to one test account.

## Mobile-first next phase

On October 23, 2026, the repository owner expressly chose to make **Android and Apple phone versions the next development priority**, rather than spending the next phase primarily hardening the already-working desktop prototype.

That decision establishes Android and iOS/iPadOS as first-class product targets now, not merely future portability possibilities.

The resulting mobile design direction is:

- keep the existing Linux/Spicetify implementation as the proven desktop source/reference adapter;
- define one platform-neutral normalized mirror-event protocol;
- build Android and iOS/iPadOS follower/playback adapters around Spotify's supported App Remote SDKs;
- preserve the rule that the follower's own Spotify app performs playback;
- do not reintroduce catalog search when the source already provides an exact Spotify track URI;
- keep source observation, event transport, and follower playback independent so the same mobile apps can later consume a desktop-observed source, a cooperative Track Mirror source, or a future supported Spotify source mechanism.

Current Spotify developer interfaces do not expose another arbitrary friend's live Listening Activity to a mobile third-party app. Therefore the first mobile milestone was initially framed around the follower side: accept an exact Track Mirror event and prove playback through Spotify App Remote.

This mobile prioritization, the separation between source observation and mobile playback, and the requirement to use one shared event model are repository-owner product/architecture decisions. AI assistance is being used to research Spotify's current interfaces and to draft/implement the resulting code and documentation.

## Rust-first unified cross-platform decision

Later on October 23, 2026, before separate Android and iOS implementations progressed far, the repository owner asked whether Track Mirror should adopt a more unified codebase that also accounts for Windows 11 and desktop macOS.

After comparing Tauri/Rust and Kotlin/Compose Multiplatform, including toolkit licensing and long-term project-survival considerations, the repository owner stated a preference for Rust and directed development to proceed.

The resulting repository-owner architecture direction is:

- **Rust is the canonical language for portable Track Mirror state, protocol, synchronization, and mirroring-decision logic.**
- **Tauri 2 is the initial cross-platform application shell, but must remain replaceable.**
- The core must remain an ordinary Rust library with no Tauri, Spotify SDK, WebView, Kotlin, Swift, or operating-system dependency.
- Kotlin and Swift remain appropriate for thin native Spotify/mobile bridges where the platform SDK requires them.
- Windows 11 and macOS are included in architectural planning now, rather than being deferred until after separate mobile applications are built.
- Existing Android and iOS experiments are to be treated as adapter prototypes that can be folded into the common architecture rather than separate homes for Track Mirror's core behavior.
- The architecture should preserve a credible escape path if Tauri is someday replaced: the Rust core should survive without rewrite and can later be called from another shell or native bindings.

This is a repository-owner product and architecture decision. The specific Rust implementation, Tauri scaffold, tests, UI code, and explanatory prose are being produced with AI assistance and should not be mischaracterized as independently human-authored code.

## First Rust implementation milestone

The first Rust-first scaffold created:

- a root Cargo workspace;
- `crates/track-mirror-core` as a framework-independent Rust crate;
- the first shared mirror engine preserving baseline-on-arm, selected-listener filtering, exact-URI play decisions, pause actions, and duplicate/out-of-order suppression;
- unit tests for those behaviors;
- `src-tauri` as a thin command bridge around the Rust core;
- a deliberately minimal framework-free shared UI under `ui/`;
- `docs/RUST_FIRST_ARCHITECTURE.md` to lock down the core/adapter boundary;
- GitHub Actions to run the Rust core test suite on relevant repository changes.

The implementation deliberately does not place Spotify-specific playback code in the Rust core. Platform adapters consume `MirrorAction` decisions and translate them into the appropriate Spotify/native calls.

## First Rust-to-native mobile playback bridge

On October 23, 2026, development moved from separate mobile adapter prototypes to a common Tauri mobile plugin boundary driven by the Rust mirror engine.

The implementation added `plugins/spotify-playback`, a Tauri plugin whose Rust side exposes one platform-identical playback contract while Android and iOS perform only the native Spotify operations that cannot live in the framework-independent core.

The resulting flow is:

1. a normalized `MirrorEvent` enters the Rust `MirrorEngine`;
2. Rust alone decides whether the event is `Ignored`, establishes a `Baseline`, produces `PlayTrack`, or produces `Pause`;
3. `Ignored` and `Baseline` cause no Spotify call;
4. `PlayTrack` and `Pause` are dispatched through the Rust plugin boundary;
5. Kotlin on Android or Swift on iOS executes the corresponding Spotify App Remote command in the follower's own Spotify app.

This preserves baseline-on-arm, selected-listener filtering, event ordering, and duplicate suppression in one Rust implementation rather than duplicating those rules in Kotlin and Swift.

The Android adapter uses Spotify Android App Remote and a reproducible fetch script for Spotify's official App Remote binary. The binary itself is excluded from the repository and remains clearly identified as third-party Spotify material.

The iOS adapter uses Spotify iOS App Remote and the `trackmirror://spotify-callback` scheme for the authorization return path. If Spotify must be awakened, the adapter uses Spotify's own authorization/play mechanism for the exact mirrored URI; the Swift layer does not independently decide what track should be mirrored.

The shared development UI was also changed so a manually injected event follows the complete Rust decision path and, on mobile, can reach the native Spotify adapter. The first post-arm event still establishes a baseline; a subsequent changed exact URI is the event intended to prove native playback on device.

This is an implementation milestone, not yet a device-validation milestone. At this point the Rust/Tauri bridge is being compile-checked in repository CI, but Android and iOS native builds and real-device Spotify playback still require platform-specific build/test environments.

The code and implementation prose in this milestone were produced with AI assistance. The repository owner's human contribution being preserved here is the product concept and the architecture direction that Track Mirror use one Rust decision engine, a replaceable cross-platform shell, and thin native adapters rather than separate platform-specific implementations of the mirroring rules.

## Authorship and provenance

The product concept, requested behavior, terminology, functional requirements, architectural constraints, portability requirements, mobile-priority decision, Rust preference, framework-independence requirement, and iterative design choices were supplied and directed by the repository owner. AI assistance is being used as a development tool for drafting, research, organization, and implementation support.

This record should be updated when material product decisions, architecture changes, experiments, or implementation milestones occur. The record should distinguish repository-owner decisions and contributions from AI-generated implementation or prose, rather than overstating human authorship of material produced by AI assistance.


## November–December 2026 — Human-directed product decisions (retrospective supplement, recorded December 8)

**Provenance:** Reconstructed from the owner's Track Mirror instructions and dated entries in `PROJECT_STATE.md`; not a contemporaneous verbatim transcript. Earlier project-state commits remain unchanged.

| Date | Owner's human contribution | AI-assisted implementation/design distinction |
| --- | --- | --- |
| October 24–26 | Prioritized lightweight phone remote control ahead of the full mobile app; desktop remains authoritative, phone can switch targets or stop following. | LAN bridge, service and protocol implementation. |
| November 19 | Directed use of activity already visible for followed users. | Source normalization, research and draft event pipeline; authorized live mobile source not established. |
| November 29 | Required remote Start, Restart, Kill and resume controls, automatic opening of Listening Activity on relevant commands, no phone-side editing, owner-executable standalone fish updater; rejected unnecessary ZIP packaging. | Qt configuration editor, signal helper and sidebar adapter. |
| December 5–6 | Reported Daily Mix takeover; directed prevention of unwanted independent playback during mirroring and restoration of Listening Activity; required actual KDE Connect status, separate Play/Pause, and automatic dismissal of desktop controls after remote selection. | Guard logic, polling, acknowledgment, UI and recovery patches; several attempts introduced regressions. |
| December 6–8 | Identified manual source changes that lock out playback, black Spotify window, and suspected continuous monitoring as a cause; performed live isolation tests; prioritized automatic access to Listening Activity and reliable mirroring over the incorrect OFF status label. | Diagnostic strategy, consolidated scanner, event-driven panel recovery and bounded retry mechanism. Root cause not uniquely proved. |
| December 8 | Required maintenance of “See what your friends are playing” state; supplied local settings-source evidence. | Identified switch as active BuddyFeed panel state; implemented event-driven recovery rather than a separate persisted preference. |
| December 8 | Required one-left-click copying of commands and script contents, alongside direct standalone script files. | Copy controls and packaging conventions. |
| December 8 | Conceived optional “active listening only” mode: do not interrupt own music for inactive friends; automatically select the first active friend in Listening Activity. Directed Linux implementation first. | AI proposed retaining the active friend until inactive, conservative activity classification, selector implementation and tests. Live activity marker still unverified. |
| December 8 | Required last chosen mode to survive restarts; insisted general installations derive friends from each user's Listening Activity rather than hard-coded personal names. | AI selected fresh-install Auto Select with mirroring OFF, persistent command cursor, stale command rejection and source corrections. Full generic packaging audit pending. |

The owner reaffirmed the authorship-record requirement on December 8: **Verbatim:** “I hope you are continuing to record my decisions as human made”; “I hope you have been doing that the entire time”; “please make sure to do so from now on without any gaps”.

**Mandatory ongoing procedure:** Record each material owner-originated decision, design preference, instruction, approval or correction when made, not merely at a later milestone. Update this authorship history and append the corresponding session record to `DEVELOPMENT_TRANSCRIPT.md` alongside the relevant `PROJECT_STATE.md` update. Before a session handoff or a response claiming a material implementation/decision has been recorded, verify the applicable entries were successfully committed. Preserve exact owner wording where available and appropriate for the public repository; explicitly label retrospective reconstructions and gaps. Distinguish human decisions from AI suggestions, human acceptance of an AI suggestion, AI-generated implementation and prose, and live user testing versus synthetic tests. Do not publish private details or secrets. If recording fails, disclose the gap and recover it explicitly when access is restored.

This is an attribution record, not a claim that AI-generated code or this AI-drafted prose was independently authored by the owner, or a determination of copyrightability.


## December 8, 2026 — Dynamic phone friend commands and reusable testing

**Human contribution (verbatim):** “Hold on, is the KDE connect commands for following dynamic, based on the active listener data from the follow-server?” The owner then asked “how do we test this though?” and approved the assistant's proposed staged simulation and live validation: “okay lets do that please”.

The owner identified a general-distribution concern with personal static KDE Follow commands and approved testing data-driven command generation. The assistant proposed the simulation strategy, deterministic command IDs, retention on empty/offline data, safe no-op phone test rows and a reusable test harness. These are AI-assisted design/implementation decisions, not independently owner-originated code. Existing production commands have not been replaced; live phone validation remains pending.

## December 8, 2026 — Permanent Auto Select remote shortcut

Owner reported (verbatim): “the last command took active listening away from the kde connect menu”. The test cleanup deliberately removed the no-op test entry. The human-originated Auto Select mode and expectation of its availability in the phone controls are preserved. AI chose a focused permanent shortcut through the existing follow-server helper rather than restoring a fake command or introducing more monitoring. No dynamic production friend-list generation is claimed.

## December 8, 2026 — Replicate remote controls to another paired phone

Owner reported adding a second phone to KDE Connect and asked how to make the same command set, then approved a desktop one-command setup. Human-directed requirement: preserve the existing Track Mirror remote command set on another paired device. AI implementation chooses recognized helper commands only, rewrites destination-specific confirmation routing, preserves unrelated commands, and uses the existing status-device registry. No service or Spotify changes; live validation pending.

## December 8, 2026 — All-phone or individual-phone deployment

**Verbatim owner report and design direction:** “new phone works, can we make that a part of the implementation which chooses "all phones" or just a singular phone?”

The owner confirmed successful live operation of the second-phone command-copy installation and originated the selectable deployment scope requirement. AI implemented an interactive All-or-individual-device selection, with explicit device names, a noninteractive equivalent, deterministic source selection when equivalent, and multi-destination backup/rollback. The choice concerns installing/updating commands, not revoking other paired devices or independent playback. Saved pairing metadata does not reliably identify phones; All includes all explicitly listed trusted paired devices. This implementation distinction is AI-selected and disclosed. The new updater has isolated test coverage but no live validation yet.

## December 9, 2026 — Desktop regression reported after multi-phone deployment

Owner reported verbatim: “this installer removed the track mirror from the base computer”. This is the owner's live observation of a regression after running the All Phones updater; specific missing surface (Spotify topbar or desktop launcher) and causation have not yet been established. Owner's existing requirements to preserve desktop mirroring and working phone controls remain in force. AI inspected the exact delivered installer; its write paths are KDE device command configs, existing status registry, lock and backup files, not Spicetify or launcher files. Recommended targeted reapplication/relaunch, not a full reinstall. No verified recovery yet.

### December 9, 2026 — Owner-supplied Spicetify diagnostic

Owner ran `spicetify apply` and supplied output: Spicetify v2.46.2, update offered v2.46.7, `Spotify version and backup version are mismatched`, `Spotify client is in stock state`, and recommendation `spicetify backup apply`. This human-performed diagnostic establishes the unpatched client and backup mismatch, consistent with a Spotify update but not proof of its timing or cause. AI recommended closing Spotify and running `spicetify backup apply` before normal Track Mirror launch, deferring Spicetify upgrade to avoid additional variables. No runtime changes performed by assistant; recovery pending owner verification.

## December 9, 2026 — Automatic recovery at desktop startup

**Verbatim owner confirmation and approval:** “track mirror did return, lets do that”. The owner confirmed live restoration after the recommended Spicetify backup/apply recovery and approved automatic detection/recovery through the Track Mirror launcher. AI selected a bounded launch-time check, separated the existing Spotify update step from actual execution, verified installed extension injection, and implemented conservative failure handling with rollback of the launcher itself. This is an owner-approved feature, not an assertion that the implementation was independently human-authored. Automatic recovery has not yet been tested on the owner's real installation.

## December 9, 2026 — Owner's live startup installer diagnostic

Owner supplied terminal output establishing successful copying of 11 commands to a second paired phone and successful Spicetify backup/apply. The first startup recovery updater refused installation with “Expected an existing owner-owned regular launcher”. Owner approved correcting the installer (“ok”). AI implemented creation of a missing canonical launcher and safe replacement of recognized owner-owned launcher symlinks, preserving the original target and rollback state. Exact launcher absence/type remains unverified; root-owned, broken or unrecognized targets are refused. No additional owner-originated technical implementation choices inferred. Live validation pending.

## December 9, 2026 — Owner reports remote confirmation conflict

Owner reports verbatim: “Getting track mirror request not confirmed superceded by another request messages from the server”. AI inspected prior delivered KDE confirmation helper and mode-persistence bridge. The exact warning is raised when server command_id exceeds the request's captured ID, before checking follow_ack and actual desktop state. This is an observed warning, not proof that two phones issued commands or that the startup updater caused it. AI proposes a finite read-only state trace before changes; no new implementation or owner design decision inferred.

### December 9, 2026 — Remote control failure confirmed by owner

Owner is away from desktop and confirms the selected friend is not actually followed when the superseded-request warning appears (verbatim response to whether mirroring works despite warning: “No it does not”). This establishes a functional failure as reported by owner, not merely notification wording. Actual command sequence and renderer state remain unavailable. Investigate follow-server command sequencing, duplicate dispatch and persisted command cursor/acknowledgment behavior; do not presume any specific cause or suppress warnings. No changes made. Desktop diagnostic deferred until access is available.

### December 9, 2026 — Auto Select live failure reported

Owner reports verbatim: “And auto select did not work”. This is a negative live-use result, not a successful validation of Active Listening Only. Owner previously confirmed remote Follow requests fail with superseded-request warnings and is away from the desktop. It remains unknown whether Auto Select was attempted through KDE Connect or the desktop selector, whether the mode was successfully selected, and whether any source was positively active. Distinguish remote dispatch/acknowledgment failure from activity-marker classification and selection failure; test desktop Auto Select independently with a known active friend before modifying the classifier. No software changes made; retain existing stable configuration and prioritize reliable control. Synthetic tests do not establish live compatibility.

### December 9, 2026 — Crash reported following remote-control and Auto Select failures

Owner reports verbatim “yes it crashed” and confirms being at the server. This adds an owner-observed crash to the previously reported remote-control and Auto Select failures. Exact process/renderer symptoms, timing and cause are unverified. AI requested one read-only fish diagnostic capturing localhost state, Spotify processes, configured extensions, existing KDE status service activation and startup recovery log before restarting. No runtime changes or rollback executed. Prioritize isolating crash and recovering the last working desktop configuration while preserving phone command files. No claim of causal link to any individual updater.

### December 9, 2026 — Owner-supplied partial crash diagnostic

Owner supplied diagnostic tail: KDE status service `inactive`; startup recovery log records normal spotify-launcher --no-exec update checks at 18:52:23, 18:52:35, 18:52:45 EST, each reporting no update needed and all enabled Track Mirror extensions injected. No recovery/patch operation appears in the supplied lines. Three prelaunch checks within 22 seconds are observed, not proof of three successful Spotify launches or of crash causation. Earlier sections (follow-server state, process list, enabled extension names) were not supplied. AI requested a shorter read-only diagnostic for these missing sections before altering runtime. No software changes. Owner's observed test evidence preserved; exact cause remains unknown.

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

## December 12, 2026 — Software rendering as Linux installation default

**Verbatim owner instruction:** “Can we make the disabling of the GPU part of the installation routine?” This follows the owner's GPU-independent design preference and verified live flag delivery. Owner originated the installation requirement; AI selected the per-user TOML configuration helper, safe text edits verified by parsing, backups and optional --keep-gpu-settings. The opt-out and application to both Linux installers are AI implementation choices. Actual prolonged stability remains unverified; no claim that this solves the prior black screen. The setting affects all Spotify launches through spotify-launcher for the user, not solely Track Mirror.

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
