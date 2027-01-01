# MES & RivalAI Profile Catalog & Tag Reference

Comprehensive catalog of all Modular Encounters Systems (MES) and RivalAI profile types, `<Description>` header tags, registration phases in `ProfileManager.cs`, and expected tag data types.

---

## 1. Profile Manager Architecture & Registration Phases

When Space Engineers initializes, MES processes all `MyObjectBuilder_InventoryComponentDefinition` elements across 5 sequential phases in `ProfileManager.Setup()`.

```mermaid
flowchart TD
    subgraph P1 ["Phase 1: Foundation Profiles"]
        direction TB
        p1["• [MES Block Replacement] ➔ BlockReplacementProfile<br/>• [MES Dereliction] ➔ DerelictionProfile<br/>• [MES Faction Icon] ➔ FactionIconProfile<br/>• [MES Loot] ➔ LootProfile<br/>• [MES Store] ➔ StoreProfile<br/>• [MES Contract Block] ➔ ContractBlockProfile<br/>• [MES Weapon Mod Rules] ➔ WeaponModRulesProfile<br/>• [MES Zone] ➔ Zone<br/>• [MES Zone Conditions] ➔ ZoneConditionsProfile<br/>• [MES Bot Spawn] ➔ BotSpawnProfile<br/>• [RivalAI Chat] / [MES AI Chat] ➔ ChatProfile<br/>• [RivalAI Spawn] / [MES AI Spawn] ➔ SpawnProfile<br/>• [MES SafeZone] ➔ SafeZoneProfile"]
    end
    subgraph P2 ["Phase 2: Encounters, Actions & Conditions"]
        direction TB
        p2["• [MES Loot Group] ➔ LootGroup<br/>• [MES Shipyard] ➔ ShipyardProfile<br/>• [MES Replenishment] ➔ ReplenishmentProfile<br/>• [MES Manipulation] ➔ ManipulationProfile<br/>• [MES Spawn Conditions] ➔ SpawnConditionsProfile<br/>• [MES Static Encounter] ➔ StaticEncounter<br/>• [MES Suit Upgrades] ➔ SuitUpgradesProfile<br/>• [RivalAI Action] / [MES AI Action] ➔ ActionProfile<br/>• [RivalAI Condition] / [MES AI Condition] ➔ ConditionProfile<br/>• [RivalAI Target] / [MES AI Target] ➔ TargetProfile<br/>• [MES Event Action] ➔ EventActionProfile<br/>• [MES Event Condition] ➔ EventCondition<br/>• [MES Player Condition] ➔ PlayerCondition"]
    end
    subgraph P3 ["Phase 3: Events & Triggers"]
        direction TB
        p3["• [MES Manipulation Group] ➔ ManipulationGroup<br/>• [MES Spawn Conditions Group] ➔ SpawnConditionsGroup<br/>• [RivalAI Trigger] / [MES AI Trigger] ➔ TriggerProfile<br/>• [MES Event] ➔ EventProfile<br/>• [MES Mission] ➔ MissionProfile"]
    end
    subgraph P4 ["Phase 4: Autopilot, Groups, Commands & Weapons"]
        direction TB
        p4["• [MES Prefab Data] ➔ PrefabDataProfile<br/>• [MES Prefab Gravity] ➔ PrefabGravityProfile<br/>• [RivalAI Autopilot] / [MES AI Autopilot] ➔ AutoPilotProfile<br/>• [MES Event TemplateGroup] ➔ TemplateEventGroup<br/>• [RivalAI TriggerGroup] / [MES AI TriggerGroup] ➔ TriggerGroupProfile<br/>• [RivalAI Waypoint] / [MES AI Waypoint] ➔ WaypointProfile<br/>• [RivalAI Weapons] / [MES AI Weapons] ➔ WeaponSystemReference<br/>• [RivalAI Command] / [MES AI Command] ➔ CommandProfile<br/>• RivalAI-Datapad* ➔ DatapadTemplates"]
    end
    subgraph P5 ["Phase 5: Behaviors & State Machines"]
        direction TB
        p5["• [RivalAI Behavior] / [MES AI Behavior] ➔ BehaviorTemplates<br/>Subclasses: CoreBehavior, CargoShip, Fighter, HorseFighter, Horsefly, Hunter, Nautical, Passive, Scout, Sniper, Strike"]
    end

    P1 --> P2 --> P3 --> P4 --> P5
```

---

## 2. Profile Definitions & Header Syntax

Every profile must be defined inside an `<EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">` block with a single `<SubtypeId>` and its configuration declared inside `<Description>`.

### A. Behavior Profiles
- **Header**: `[RivalAI Behavior]` or `[MES AI Behavior]`
- **Key Tags**:
  - `[BehaviorName:<Subclass>]`: `CoreBehavior`, `Passive`, `CargoShip`, `Escort`, `Fighter`, `HorseFighter`, `Horsefly`, `Hunter`, `Nautical`, `NauticalRoutes`, `Patrol`, `RouteNavigation` (master `e5007c3`, not released yet; `route_navigation.md`), `Scout`, `Sniper`, `Strike`, `Vulture` (`BehaviorManager.cs` / `ProfileManager.cs`). `FighterPlane` and `HorseNautical` are reachable only at runtime via `[ChangeBehaviorSubclass:true]` + `[NewBehaviorSubclass:]`.
  - `[AutopilotData:<SubtypeId>]`: Reference to `[RivalAI Autopilot]`.
  - `[TargetData:<SubtypeId>]`: Reference to `[RivalAI Target]`.
  - `[WeaponSystem:<SubtypeId>]` (alias `[WeaponsSystem:]`): Reference to `[RivalAI Weapons]`.
  - `[Triggers:<SubtypeId>]`: Direct trigger references. **[HARD] One SubtypeId per tag**: repeat the tag for each trigger (`[Triggers:A]` `[Triggers:B]`). `[Triggers:A,B]` is read as a single name `A,B` (`TagParse.TagStringCheck`, no comma split), so neither loads (`BehaviorSetup` log: `Could Not Add Trigger Profile To Behavior`). Same inside a `[RivalAI TriggerGroup]`.
  - `[TriggerGroups:<SubtypeId>]`: Trigger group references, also one per tag.
  - `[RemoteControlCode:<string>]`: Custom identifier tag for grid targeting and commands.
  - `[UseRetreatTimer:bool]`, `[UseNoTargetTimer:bool]`, `[UsePlayerDistanceTimer:bool]`: Despawn timer gates (`DespawnSystem.cs`; `UsePlayerDistanceTimer` defaults to `true` — 150 s beyond 25 km from any player despawns the grid).

### B. Trigger Profiles
- **Header**: `[RivalAI Trigger]` or `[MES AI Trigger]`
- **Required Gate**: `[UseTrigger:true]` (Omission causes the trigger to never fire).
- **Key Tags**:
  - `[Type:<TriggerType>]`:
    - `Timer`: Periodic time check via `MinCooldownMs` and `MaxCooldownMs`.
    - `PlayerNear`: Fires when a player enters `TargetDistance`.
    - `TargetNear` / `TargetFar`: Fires based on distance to target grid.
    - `Damage`: Fires when the grid takes damage of a listed type. **[HARD] Needs `[DamageTypes:Any]`** (or specific type names): the list starts empty and the check is `DamageTypes.Contains(type) || DamageTypes.Contains("Any")` (`TriggerSystem.cs:572`), so without it the trigger never fires. `[ExcludedDamageTypes:]` filters types out.
    - `Compromised`: **[HARD]** Fires when the behavior's Remote Control stops working (no power, damaged, turned off) or is removed, after it had worked, on a grid that was NPC-owned and is not being closed (`CoreBehavior.RemoteCompromiseCheck`). It is checked only when the remote's working state changes. From MES 2.76.00 (`64476e8`) a remote that stops working while the game's EMP disrupts the grid's power counts as still working, so an EMP alone no longer fires it (`/MES.IGGB`: `Block EMPd`). Nothing re-checks the remote when the EMP ends, so on 2.76.00-2.77.00 two kills during an EMP never fire it (confirmed in setk engine runs against 2.77.00): the grid loses all power for real (the remote stays "working", and `IsAIReady()` stays true), or the remote itself is destroyed (its working state was already off, so only `RemoteIsClosing` checks, and it still sees "working"; `CoreBehavior.cs:1624-1669`). Removing the whole grid during an EMP fires nothing either, as without one. A reward, despawn or chat that must follow every kill can't hang on `Compromised` alone while players have EMP weapons. **Fixed in 2.77.01 by PR #481 (`180cf5d`, `16e0e86`, `3ff5d35`)**: while EMP'd the behavior re-checks the remote about once a second (`RunMainBehavior`), so a grid that really lost power fires `Compromised` within about a second of the EMP ending, and a remote destroyed during the EMP counts as not working and fires it at once (`RemoteIsClosing`). The whole grid closing still fires nothing (the grid's `OnMarkForClose` sets `IsParentGridClosed` first).
    - `CommandReceived`: Fires on receiving a broadcast code (`CommandReceiveCode`). **[HARD]** Player chat never fires it: MES sends a player's non-`/MES.` chat line as a `PlayerChat` command (`ChatManager.ProcessServerChat`), but no tag sets a trigger's `CommandCodeType`, which stays `DroneAntenna` (`TriggerProfile.cs`), so the types never match. From 2.77.00 (PR #476, #478) the server fills in the chat sender's identity, admin flag, entity and position itself.
    - `BehaviorTriggerA`–`G`: Triggered internally by AI behaviors (e.g. waypoint arrival, strike breakaway).
    - `Session`: Fires once per game session/load.
    - `ButtonPress`: Fires from a button panel on **this** grid (`[ButtonPanelName:]` supports variables since MES 2.74.00; buttons on other grids no longer fire it since MES 2.74.03). **[HARD] A button with an empty toolbar slot never fires it**: the game's `MyButtonPanel.ActivateButton` returns before it raises `ButtonPressedTerminalName` when the slot has no item, and again when the item is disabled. A prefab's panel must ship with every used slot bound to some action (for example On/Off on a pipe or light), or players have to set the toolbar by hand.
    - `HealthPercentage`: **[HARD]** fires while grid integrity is **at or above** `[PercentageOfHealthRemaining:]` (`TriggerChecks.cs:386` uses `>=`), not when it drops below. For "below X%", use a `Damage` trigger with a Condition `[CheckHealthPercentage:true]` + `[MaxPercentageOfHealthRemaining:X]`.
    - `Despawn` / `DespawnMES`: fire when this grid is removed. `Despawn` is the behavior's own despawn; `DespawnMES` covers every MES removal but only runs when `[DespawnTypeFromSpawner:]` is `Any` or an exact source string (`behaviors_and_autopilot.md` §9).
    - `PaymentSuccess` / `PaymentFailure`: Fire after a `[ChangePlayerCredits:true]` / `[ChangeNpcFactionCredits:true]` action.
    - Also: `AcquiredTarget`, `ChangedTarget`, `SwitchedTarget`, `LostTarget`, `HasTarget`, `NoTarget`, `NoWeapon`, `TurretTarget`, `TargetInSafezone`, `PlayerFar`, `PlayerKnownLocation`, `Position`, `WaypointNear`/`WaypointFar` (see crash note in `diagnostics_and_troubleshooting.md` §4.4), `InsideActiveZone`/`OutsideActiveZone` (and the non-Active variants), `HealthPercentage`, `ActiveWeaponsPercentage`/`ActiveGunsPercentage`/`ActiveTurretsPercentage`, `SensorActive`/`SensorIdle`, `JumpRequested`/`JumpCompleted`, `Weather`, `Retreat`, `Despawn`/`DespawnNear`/`DespawnFar`/`DespawnMES`.
    - `Manual` (convention): MES has no check for this value, so the trigger never fires on its own — only `[ManuallyActivateTrigger:true]` + `[ManuallyActivatedTriggerNames:]`/`[ManuallyActivatedTriggerTags:]` fires it (that path ignores `Type` entirely, §6). Any other unrecognized `Type` value behaves the same way, silently.
  - `[StartsReady:bool]`: If `true`, fires immediately on spawn without waiting for initial cooldown. (Also a `[RivalAI Chat]` tag, and a `[RivalAI Spawn]` tag since MES 2.74.04.)
  - `[MaxActions:<int>]`: Execution limit (`-1` = infinite, `1` = one-shot). **[HARD] One-way**: once `TriggerCount >= MaxActions`, `TriggerProfile.ValidateTrigger` sets `UseTrigger = false` on every evaluation, and nothing resets `TriggerCount`, so `[EnableTriggers:true]` cannot bring it back. A trigger that must fire again uses `[MaxActions:-1]` and disables itself from its own action.
  - `[Conditions:<SubtypeId>]`: Reference to `[RivalAI Condition]`.
  - `[Actions:<SubtypeId>]`: Reference to `[RivalAI Action]`.
  - `[ToggleWithTriggerProfile:<SubtypeId>]`: Mutually exclusive trigger toggle.
  - `[ToggledProfileResetsCooldown:bool]`: Resets paired trigger timer on toggle.

### C. Action Profiles (RivalAI Grid-Bound)
- **Header**: `[RivalAI Action]` or `[MES AI Action]`
- **Key Capabilities**:
  - **Spawning**: `[SpawnEncounter:true]` + `[Spawner:<SubtypeId>]`.
  - **Chat/Audio**: `[UseChatBroadcast:true]` + `[ChatData:<SubtypeId>]`, `[PlayDialogueCue:true]` + `[DialogueCueId:<string>]` (dialogue banks, shared chat-profile state, chance rolls, tokens, range: `dialogue_and_chat.md`).
  - **Weapons**: `[SetWeaponsToMaxRange:true]` / `[SetWeaponsToMinRange:true]`. (Weapon randomization is a spawn-time `[MES Manipulation]` feature; no action re-rolls weapons.)
  - **Credits** *(fixed in MES 2.74.03)*: `[ChangePlayerCredits:true]` + `[ChangePlayerCreditsAmount:]` (or `[ChangePlayerCreditsAmountCounter:{CounterName}]`, 2.74.00), and `[ChangeNpcFactionCredits:true]` + `[ChangeNpcFactionCreditsAmount:]` (or the new `[ChangeNpcFactionCreditsAmountCounter:{CounterName}]`). A deduction now fails (→ `PaymentFailure`) only when it would take the balance below zero; before the fix, deductions always "succeeded", and the NPC-faction path read the *player* amount/counter tags.
  - **Locations in variables** *(2.74.00)*: `[SetCustomVector3Ds:true]` + `[CustomVector3Ds:name,{X:0 Y:0 Z:0}]` stores a location in the NPC's own data (`[CustomVector3DsFromVariable:name,{other}]` copies another one or a sandbox Vector3D). `[ProcessStaticEncountersAtLocation:true]` + `[ProcessStaticEncountersLocationVariable:{name}]` and `[TeleportPlayers:true]` + `[TeleportPlayerCoordsVariable:]` then use it instead of fixed coords. **[HARD]** The NPC form is written with braces (`{name}`). From 2.77.00 (`16226e1`) the teleport first reads a sandbox Vector3D whose name is the tag text as written, so a global location (from `[SaveLocationToSandboxVariable:true]` + `[LocationSandboxVariableName:]`, or the Event Action `[SetSandboxVector3Ds:true]`) is named without braces. `[MinPlayerCreditBalanceCounter:{name}]`/`[MaxPlayerCreditBalanceCounter:{name}]` (Player Condition) read the balance limits from the NPC's custom counters the same way.
  - **Reputation**: `[ChangeReputationWithPlayers:true]` + `[ReputationChangeRadius:]`/`[ReputationChangeFactions:]`/`[ReputationChangeAmount:]` (players in radius), `[ChangeAttackerReputation:true]` + `[ChangeAttackerReputationFaction:]`/`[ChangeAttackerReputationAmount:]` (damage owner). `[ReputationChangesForAllAttackPlayerFactionMembers:true]` extends the attacker change to every member of the attacker's faction, offline members included. **[HARD]** Before MES 2.74.05 the members were collected but never applied (`FactionHelper.ChangePlayerReputationWithFactions` looped the original list), so the flag did nothing; same for the `[MES Event Action]` `[ReputationChangesForAllRadiusPlayerFactionMembers:true]`. **[HARD]** RivalAI Actions never parse `[ReputationChangesForAllRadiusPlayerFactionMembers:]` (the field exists but `ActionReferenceProfile.cs` has no parser entry), so the radius change cannot reach faction members from a RivalAI Action; use an MES Event Action.
  - **Between factions** (RivalAI and Event Actions): `[ChangeReputationBetweenFactions:true]` + `[ChangeReputationFactionsFrom:]`/`[ChangeReputationFactionsTo:]`/`[ChangeReputationFactionsAmounts:]`/`[ChangeReputationFactionsTargets:]`. **[HARD]** Up to 2.77.00 the From/To entries resolve only the variables `{Self}`, `{Attacker}`, `{Friendlies}`, `{Neutrals}` and `{Enemies}` (`FactionHelper.GetFactionsParsed`); a real faction tag gives an empty list and the action does nothing after logging "Attempting Reputation Change Between Factions". An Event Action has no remote or attacker, so none of the variables resolve there and the action can never change anything (MES #347). From 2.77.01 (`b643a23`, PR #497) a real tag resolves (a misspelled one still does nothing). Amounts and Targets are read by the From index, so give them at least as many entries as From, or the action stops on an index error. To pass the change on to faction members, RivalAI Actions use `[ChangeReputationPropagatesToPlayers:true]` and Event Actions `[ReputationChangesForAllRadiusPlayerFactionMembers:true]`. Up to master `6eab7a4` it changes both sides' players toward the From faction only (`FactionHelper.cs:512-519`), so to move attacking players' own reputation with an NPC faction, put the NPC faction in From and `{Attacker}` in To.
  - **Autopilot**: `[ChangeAutopilotProfile:true]` + `[AutopilotProfile:Primary/Secondary/Tertiary]`, `[ChangeAutopilotSpeed:true]` + `[NewAutopilotSpeed:<float>]`, `[ChangeAutopilotMinAltitude:true]` + `[NewAutopilotMinAltitude:<float>]` (use `-1` to reset).
  - **Trigger Control**: `[EnableTriggers:true]` + `[EnableTriggerNames:...]`, `[DisableTriggers:true]` + `[DisableTriggerNames:...]`, `[ResetCooldownTimeOfTriggers:true]` + `[ResetTriggerCooldownNames:...]`.
  - **Tag-Based Trigger/Event Broadcasts**: `[ManuallyActivateTrigger:true]` + `[ManuallyActivatedTriggerTags:...]`, `[EnableTriggerTags:...]`, `[DisableTriggerTags:...]`, `[ResetTriggerCooldownTags:...]`, `[ActivateEvent:true]` + `[ActivateEventTags:...]`, `[ToggleEvents:true]` + `[ToggleEventTags:...]`, `[ResetCooldownTimeOfEvents:true]` + `[ResetEventCooldownTags:...]` — full pool/master-gate/token-support table: §6 below.
  - **Command Broadcasting**: `[BroadcastCommandProfiles:true]` + `[CommandProfileIds:...]`.
  - **[HARD] Grid vs sandbox variables**: `[SetBooleansTrue/False:]`, `[SetCounters:]`, `[IncreaseCounters:]`/`[DecreaseCounters:]` write the **grid's own** variables (`BehaviorSettings.SetCustomBool`/counters). Anything an MES Event, another grid, a plugin or a HUD must read needs the sandbox variants (`[SetSandboxBooleansTrue/False:]`, `[SetSandboxCounters:]`, `[IncreaseSandboxCounters:]`, ...). Sandbox variables are **one session-wide namespace** (`MyAPIGateway.Utilities.SetVariable`): two systems writing the same bare name overwrite each other, so prefix every shared name with its owner (`KHAANEPH_Tier`, not `Tier`) and keep one writer per variable.
  - **Zones & Known Player Locations**: `[ChangeZoneAtPosition:true]`/`[ChangeZoneOnlyByName:true]` + `[ZoneName:<PublicName>]` for radius, active state and zone custom bools/counters; `[CreateKnownPlayerArea:true]` for KPLs. Custom bool/counter changes only work from MES 2.74.04 — see `events_and_zones.md` §4 rules 2, 6, 7.
  - **Share Mode**: `[ChangeBlocksShareModeAll:true]` + `[BlockNamesShareModeAll:...]` (exact block `CustomName`, all linked grids; fixed in 2.74.04).
  - **Store Updates**: `[ApplyStoreProfiles:true]`, `[ClearStoreContentsFirst:true]`, `[StoreBlocks:...]`, `[StoreProfiles:...]`.
  - **Container Loot**: `[ApplyContainerTypeToInventoryBlock:true]` + `[ContainerTypeBlockNames:...]` + `[ContainerTypeSubtypeIds:...]`.
  - **SafeZone Generation**: `[CreateSafeZone:true]`, `[SafeZoneProfile:...]`, `[LinkSafeZoneToRemoteControl:true]`, `[SafeZonePositionGridCenter:true]`.
  - **Despawn/Retreat**: `[Retreat:true]`, `[ForceDespawn:true]`. Triggers that react to removal: `Type:Despawn`, `Type:DespawnMES` (needs `[DespawnTypeFromSpawner:]`; `behaviors_and_autopilot.md` §9).
  - **HUD GPS**: `[AddGPSToPlayers:true]` + `[GPSNames:]`/`[GPSDescriptions:]`/`[GPSColors:]`/`[GPSColorVariables:]` (MES 2.75.00; colour channel order and details in `events_and_zones.md` §2.A).
  - **Diagnostic Debugging**: `[DebugMessage:<Text>]` (Direct chat test message with token evaluation; do not use in production).

### D. Condition Profiles (RivalAI Grid-Bound)
- **Header**: `[RivalAI Condition]` or `[MES AI Condition]`
- **Gate**: none needed. `[UseConditions:]` defaults to `true` (`ConditionReferenceProfile` constructor); `[UseConditions:false]` switches the profile off.
- **Key Tags**:
  - `[MatchAnyCondition:bool]`: If `false` (default), all conditions must match (AND). If `true`, any match passes (OR).
  - `[CheckGridSpeed:bool]`, `[MinGridSpeed:<float>]`, `[MaxGridSpeed:<float>]`.
  - `[CheckTargetDistance:bool]`, `[MinTargetDistance:<double>]`, `[MaxTargetDistance:<double>]`. (RivalAI Conditions have no `CheckPlayerNear`; use a `PlayerNear` trigger or a `[MES Player Condition]` via `[CheckPlayerCondition:true]` + `[PlayerConditionIds:]`.)
  - `[CheckPlayerReputation:bool]`, `[MinPlayerReputation:<int>]`, `[MaxPlayerReputation:<int>]`.
  - `[CheckCustomCounters:bool]`, `[CustomCounters:<string>]`, `[CustomCountersTargets:<int>]`, `[CounterCompareTypes:<Enum>]`. **[HARD]** `[CustomCounters:{SelfScore}]` checks this NPC's prefab-data `Score` instead of a counter, `{CommandScore}` the `Score` of the NPC that sent the received command (`ConditionProfile.cs:352`).
  - `[CommandCheckFromParent:bool]`, `[CommandFromParent:bool]`. Matches by parent Remote Control entity only since MES `0900b20` (2026-10-12); before, it matched any sender with the same owner. See `behaviors_and_autopilot.md` §5B/B2 (`[MatchReceiverParent/Child/Escort/Leader:]` command filters).
  - `[MatchTerrainType:bool]` with `[TerrainTypeWhitelistNames:]` / `[TerrainTypeBlacklistNames:]` (voxel `MaterialTypeName`, e.g. `Rock`). **[HARD]** From 2.75.03 (`ed9f908`, PR #440) it checks the terrain under the grid's current position; with no terrain (space) the whitelist is ignored. Up to 2.75.02 it compared against the terrain sampled once at spawn time, around the spawn request position (usually the player), not under the grid.

### E. Autopilot Profiles
- **Header**: `[RivalAI Autopilot]` or `[MES AI Autopilot]`
- **Key Tags**:
  - `[IdealMinSpeed:<float>]`, `[IdealMaxSpeed:<float>]`, `[MaxSpeedTolerance:<float>]`.
  - `[MinimumPlanetAltitude:<float>]`, `[IdealPlanetAltitude:<float>]`, `[AltitudeTolerance:<float>]`.
  - `[WaypointTolerance:<float>]`, `[SlowDownOnWaypointApproach:bool]`, `[ExtraSlowDownDistance:<float>]`.
  - `[FlyLevelWithGravity:bool]` (level mode: pitch to level, hover thrust routine) and `[UseSurfaceHoverThrustMode:bool]` (ground-hugging step pathing) are separate switches: `behaviors_and_autopilot.md` §3A.
  - `[UseVelocityCollisionEvasion:bool]`, `[CollisionEvasionWaypointCalculatedAwayFromEntity:bool]`.
  - `[AllowStrafing:bool]`, `[StrafeMinDurationMs:<int>]`, `[StrafeMaxDurationMs:<int>]`.
  - `[UseProjectileLeadPrediction:bool]`.
  - `[LimitPitchTurning:bool]` (2.75.03+; `behaviors_and_autopilot.md` §3).
  - `[AttackRunDistancePlanet:<float>]`, `[AttackRunBreakawayDistance:<float>]`, `[OffsetPlanetMinDistFromTarget:<float>]` (the `Strike*` names are behavior-level tags that an attached autopilot profile overrides).
  - `[AttackRunMaxTimeTrigger:<int>]`: seconds before a `Strike`/`FighterPlane` run ends and the plane returns to approach; -1 (default) is off, the timer restarts each run. MES 2.77.01+ (PR #482, `201418b`); 2.77.00 and earlier never parse it (`aircraft_behaviors_and_tuning.md` §1).
  - `[BarrelRollMinDurationMs:<int>]`, `[RamMinDurationMs:<int>]`.
  - **Aircraft Flight Model** (`[UseAircraftFlightModel:true]` master gate; ignored when false): `[MaxAngleFromVelocity:<double>]` (nose-to-velocity limit, 0–180°, default 180), `[RollIntoTurnsMultiplier:<float>]` (banks into turns in gravity, default 0), `[MaxBankAngle:<double>]` (bank angle cap, 0–89°, default 45), `[ReturnToLevelMultiplier:<float>]` (rolls wings level when idle, 0–1, default 0), `[ReturnToLevelSpeedCutOff:<double>]` (speed threshold for level return, default 10 m/s), `[MaxRotationStep:<double>]` (caps the gap between commanded and current angular velocity, default 0; suggested 0.5 on any gyro-steered NPC, ground vehicles included: §3G). Details: `behaviors_and_autopilot.md` §3F.

### F. Target Profiles
- **Header**: `[RivalAI Target]` or `[MES AI Target]`
- **Key Tags**:
  - **[HARD]** `[UseCustomTargeting:true]` master gate (targeting is skipped without it).
  - `[Target:Player|Grid|Block|PlayerAndGrid|PlayerAndBlock|Coords]`, `[BlockTargets:Guns|Thrusters|Power|...]`, `[GetTargetBy:ClosestDistance]`.
  - `[MaxDistance:<double>]` (default 12000).
  - `[MatchAllFilters:Relation]` + `[Relations:Enemy]`, `[MatchAllFilters:Powered]`, `[MatchAllFilters:OutsideOfSafezone]`.
  - Full enum lists: `behaviors_and_autopilot.md` §4.

### G. MES Event Profiles (Global Session-Bound)
- **Header**: `[MES Event]`
- **Key Tags**:
  - `[UseEvent:true]`.
  - `[UniqueEvent:bool]`: If `true`, runs only once per world save.
  - `[MinCooldownMs:<int>]`, `[MaxCooldownMs:<int>]`.
  - `[ConditionIds:<SubtypeId>]`: Reference to `[MES Event Condition]`.
  - `[ActionIds:<SubtypeId>]`: Reference to `[MES Event Action]`.
  - `[ActionExecution:<Enum>]`: `All`, `Random`, `Sequential` or `Condition`. **[HARD] `Condition`** (`EventManager` + `Event.ActivateEventActions`) runs exactly **one** action: the one whose index equals the index of the **last** satisfied condition (`EventCondition.AreConditionsMet` keeps overwriting `index`). Pair it with `[UseAnyPassingCondition:true]`, keep `ConditionIds` and `ActionIds` index-aligned and equal in length, and order conditions so the one that should win a tie comes last. One event can host a whole tier ladder this way.

### H. MES Event Action Profiles
- **Header**: `[MES Event Action]`
- **Master Gates Required**:
  - `[ChangeCounters:true]` -> `[SetCounters:]`, `[IncreaseCounters:]`, `[DecreaseCounters:]`.
  - `[ChangeBooleans:true]` -> `[SetBooleansTrue:]`, `[SetBooleansFalse:]`.
  - `[SpawnEncounter:true]` -> `[SpawnCoords:]`, `[SpawnFactionTags:]`, `[SpawnData:]`.
  - `[ChangeZoneByName:true]` -> `[ZoneNames:]`, `[ZoneRadiusChangeTypes:]`, `[ZoneRadiusChangeAmounts:]`.
  - `[ToggleEvents:true]` -> `[ToggleEventIds:]`, `[ToggleEventIdModes:]`.
  - `[UseChatBroadcast:true]` -> `[ChatData:]`.

### I. MES Event Condition Profiles
- **Header**: `[MES Event Condition]`
- **Master Gates Required**:
  - `[CheckCustomCounters:true]` -> `[CustomCounters:]`, `[CustomCountersTargets:]`, `[CounterCompareTypes:]`. **[HARD]** A counter that was never written to sandbox storage **always fails**, whatever the comparison: `EventConditions.IsConditionMet` requires `GetVariable` to succeed, so the `0` default does not count. Create counters (e.g. a one-shot `UniqueEvent` bootstrap) before any condition reads them.
  - `[CheckTrueBooleans:true]` -> `[TrueBooleans:]`.
  - `[CheckFalseBooleans:true]` -> `[FalseBooleans:]`.
  - `[CheckPlayerNear:true]` -> `[PlayerNearCoords:]` (or a sandbox Vector3D via `[PlayerNearCoordsVariable:]`, 2.77.00+), `[PlayerNearDistanceFromCoords:]`.
  - `[CheckThreatScore:true]` -> `[ThreatScoreAmount:]`, `[ThreatScoreDistance:]`.
  - `[CheckNpcGridInWorld:true]` -> `[CheckNpcGridInWorldByName:]` (2.77.00+): an NPC grid with that exact name exists. Full table: events_and_zones.md §2B.

### J. MES Event Template & Instance Event Group Profiles
- **`[MES Event TemplateGroup]`** (`TemplateEventGroup`): lists `[MES Event Template]` ids with `[TemplateEventIds:<SubtypeId>]`, one per tag line. Instantiated by `[AddInstanceEventGroup:true]` + `[InstanceEventGroupId:]` (+ `[InstanceEventGroupReplaceKeys:]`/`[InstanceEventGroupReplaceValues:]`) on an Event or RivalAI Action, or by a `[MES Mission]`. **All** templates in the group become live event instances; there is no random pick and no `[TemplateGroupId:]`/`[Templates:]` tag.
- **`[MES Event Template]`** / **`[MES Event Condition Template]`** / **`[MES Event Action Template]`**: full Event / Event Condition / Event Action bodies stored as text and token-replaced per instance (replace keys + `{InstanceId}`).
- **[HARD] `[ContractBlocks:<CustomName>]`** (RivalAI Action): string list paired by index with `[ContractBlockProfiles:]`, gated by `[ApplyContractProfiles:true]`. **Pairing trap**: the loop stops at the shorter list, so every extra board needs its own `[ContractBlockProfiles:]` line too (events_and_zones.md §5D). Example:
  ```
  [ApplyContractProfiles:true]
  [ClearContractContentsFirst:true]
  [ContractBlocks:NPC Contracts]
  [ContractBlockProfiles:ModPrefix-ContractBoard-Escort]
  ```
- **`[IssueMissions:true]`** *(2.77.00+; RivalAI and Event Actions)*: puts a mission's contract on a contract block (own grid, or another NPC grid by name with `[ContractBlockHostNpcGridNames:]`) and accepts a separate copy for each player who passes the listed player conditions (events_and_zones.md §5G).
- Full mechanics and example: [`references/events_and_zones.md`](references/events_and_zones.md) §5.

### K. Manipulation Profiles
- **Header**: `[MES Manipulation]`
- **Key Tags**:
  - `[UseBlockReplacerProfile:bool]` + `[BlockReplacerProfileNames:<SubtypeId>]` (or `[UseBlockReplacer:bool]` + `[ReplaceBlockOld:]`/`[ReplaceBlockNew:]`).
  - `[RandomizeWeapons:bool]`, `[WeaponRandomizerTargetWhitelist:...]`, `[WeaponRandomizerTargetBlacklist:...]`.
  - `[UseGridDereliction:bool]` + `[DerelictionProfiles:<SubtypeId>]`.
  - `[ClearExistingContainerTypes:bool]`.
  - `[AssignContainerTypesToAllCargo:<ContainerTypeId>]`.
  - `[UseContainerTypeAssignment:true]` -> `[ContainerTypeAssignBlockName:<TerminalName>]`, `[ContainerTypeAssignSubtypeId:<ContainerTypeId>]` (counts must match 1:1), or `[ContainerTypeAssignmentReference:BlockName|ContainerTypeId,...]`.
  - `[RecolorGrid:bool]` + `[RecolorOld:<Vector3D>]`/`[RecolorNew:<Vector3D>]`, `[RecolorHuesFrom:<double list>]`/`[RecolorHuesTo:<double list>]` (master `6eab7a4`, hue only, 0-1; `manipulation_and_dereliction.md` §1), `[AssignGridSkin:<string>]`, `[SkinRandomBlocks:bool]`.
  - `[ConfigureSpecialNpcThrusters:bool]` + `[RestrictNpcIonThrust:]`/`[RestrictNpcAtmoThrust:]`/`[RestrictNpcHydroThrust:]`.

### L. Loot Profiles
- **Header**: `[MES Loot]`
- **Key Tags**:
  - `[ContainerTypes:<ContainerTypeId>]`.
  - `[ContainerBlockTypes:<TypeId/SubtypeId>]`.
  - `[MinBlocks:<int>]`, `[MaxBlocks:<int>]`.
  - `[AppendNameToBlock:bool]`, `[AppendedName:<string>]` (only blocks with a saved custom name get the suffix: `manipulation_and_dereliction.md` §6D).
  - `[AddDatapads:bool]`, `[DatapadFileSource:<SubtypeId>]`, `[DatapadCount:<int>]`. A datapad needs a block with a saved inventory: `manipulation_and_dereliction.md` §6D.

### M. Faction Icon Profiles
- **Header**: `[MES Faction Icon]`
- **Purpose**: Bypasses the vanilla `SANDBOX_0_0_0_.sbs` save lock and Keen's default black faction color bug by programmatically updating faction colors via `MyAPIGateway.Session.Factions.EditFaction(...)` in memory during startup (Phase 1).
- **Key Tags**:
  - `[Faction:<FactionTag>]`: Target NPC faction tag (e.g. `SPRT`, `TRAD`).
  - `[Color:{X:<float> Y:<float> Z:<float>}]`: Primary icon/symbol color vector (values 0.0 to 1.0).
  - `[Background:{X:<float> Y:<float> Z:<float>}]`: Faction icon background color vector (values 0.0 to 1.0).

---

## 3. Tag Data Types & Syntax Reference

| Parser Function in MES | SBC Tag Syntax | Expected Format / Example |
| :--- | :--- | :--- |
| `TagBoolCheck` | `[TagName:true]` | `true` or `false` (`bool.TryParse`, case-insensitive) |
| `TagCheckEnumCheck` | `[GridDestructible:Yes]` | **`Yes`, `No` or `Ignore` only, case-sensitive.** `true`/`false`/`yes` are ignored and the field stays `Ignore`, so the action does nothing; since MES 2.74.04 each bad value is logged (`Could not parse tag ... (expected Yes, No or Ignore)`). Used by `GridDestructible`, `SubGridsDestructible`, `GridEditable`, `SubGridsEditable` (RivalAI Action) and `IsStatic` (RivalAI Target). |
| `TagBoolEnumCheck` | `[TagName:True]` | `True`, `False` or `None` (case-insensitive); anything else resets the field to `None` |
| `TagIntOrDayCheck` | `[KnownPlayerAreaTimer:30]` | Integer, or the literal `Day` (one in-game day-cycle length in minutes) |
| `TagStringCheck` | `[TagName:Value]` | Plain text string |
| `TagStringListCheck` | `[TagName:ValA,ValB]` | Comma-separated strings |
| `TagIntCheck` | `[TagName:10]` | Integer number |
| `TagIntListCheck` | `[TagName:10,20]` | Comma-separated integers (**Note: strips 0 in certain tags**) |
| `TagFloatCheck` | `[TagName:15.5]` | Decimal number |
| `TagDoubleCheck` | `[TagName:25000.0]` | High-precision decimal number |
| `TagVector3DCheck` | `[TagName:{X:0 Y:0 Z:0}]` | 3D vector coordinates |
| `TagVector3DListCheck` | `[TagName:{X:0...},{X:1...}]` | Comma-separated 3D vectors |
| `TagCompareEnumCheck` | `[TagName:GreaterOrEqual]` | `Greater`, `GreaterOrEqual`, `Less`, `LessOrEqual`, `Equal`, `NotEqual` |
| `TagDirectionEnumCheck`| `[TagName:Forward]` | `Forward`, `Backward`, `Left`, `Right`, `Up`, `Down` |

**[HARD]** Every `TagParse` value parser except `TagCheckEnumCheck` (logs since 2.74.04) fails silently: a value it can't parse leaves the field at its default (or `None` for `TagBoolEnumCheck`), with no log line. `TagModifierEnumCheck` (`[ZoneRadiusChangeType(s):]`, `[ZoneCustomCounterChangeType:]`) accepts only `Set`, `Add`, `Subtract`, `Multiply`, `Divide`. `scripts/audit_unknown_tags.py` checks bool, Yes/No/Ignore, BoolEnum, ModifierEnum, int, long, float, double and int-or-Day values against the parser each tag actually uses (the cache records it as `parser`).

**[HARD] Repeating a tag in one profile.** MES runs the setter once per Description line, in order.
- A **single-value** tag (bool, int, double, string, Vector3D, most enums) overwrites the same field each time, so only one copy takes effect: the last that parses. A later copy that does not parse is skipped and the earlier value stays, except a True/False/None (`TagBoolEnumCheck`) tag, which resets to `None`, and a string tag, which takes any text. A copy-pasted `[UsePlayerDistanceTimer:true]` ... `[UsePlayerDistanceTimer:false]` silently ends up `false`.
- **Aliases** set the same field: `[WeaponSystem:A]` + `[WeaponsSystem:B]` uses B only, and so do `[Strict:]`/`[StrictTerritory:]` and `[UseZoneAnnounce:]`/`[AnnounceArriveDepart:]` (MES Zone). `[DecreaseAntennaThoughtBubblePercentage:]` sets the *Increase* flag (a parser bug up to at least 49b3380), so it acts as an alias of `[IncreaseAntennaThoughtBubblePercentage:]`.
- **List** tags (`TagStringListCheck` and the other `List` parsers, e.g. `[RequiredOffers:]`, `[Triggers:]`) append every copy. **Flag** tags OR the copies together, so a copy can add a flag but never remove one: `[Owners:]`, `[Relations:]` (RivalAI Target), `[AllowedActions:]` (MES SafeZone), `[Relation:]` (RivalAI Command), `[CommandRelation:]` (RivalAI Condition).
- **Dictionary** tags add each copy with `Dictionary.Add`: the same key twice throws `ArgumentException`, and an entry without its comma throws `IndexOutOfRangeException`. Either one throws while MES loads the profile, so write each key once.
- `[BehaviorName:]` is not read per line: `BehaviorManager` checks the whole text for each `[BehaviorName:X]` in a fixed code order (`CoreBehavior`, `CargoShip`, `Escort`, `Fighter`, `HorseFighter` ...), so with two copies the type earlier in that order wins, whatever the order in the file.

`audit_unknown_tags.py` reports single-value tags and aliases set twice from the cache's `repeatable` and `field` keys; copies with the same value are notes that do not fail the audit. The 14 tags parsed by custom code have no `repeatable` value and are not checked. XML files MES deserializes (store items, world `Config-*.xml`) follow other rules: the FIRST copy of a repeated value wins and the LAST copy of a repeated list wrapper ([`sbc_xml_editing_guide.md`](sbc_xml_editing_guide.md) §C).

---

## 4. Built-in MES Core Profiles

Modular Encounters Systems (MES) and RivalAI ship with default, built-in profiles that modders can reference directly in their encounters without defining them in custom `.sbc` files:

### A. Manipulation Profiles
- `MES-Manipulation-RivalAi` / `MES-Manipulation-RivalAI`: Default manipulation profile that enables RivalAI processing on spawned grids (`[UseRivalAi:true]`, `[RivalAiReplaceRemoteControl:true]`). Required on legacy-style spawn groups to hand control to RivalAI.
- `MES-Manipulation-Loot`: Default inventory container population profile.
- `MES-Manipulation-Dereliction`: Default dereliction setup applying cosmetic block damage.
- `MES-Manipulation-DamageReduction`: Default resistance modifiers applied to NPC hulls.

### B. Behavior Templates
- `MES-Generic-Behavior-Passive`: Basic stationary/passive behavior for static installations or derelicts.
- `MES-Generic-Behavior-Patrol`: Basic wandering patrol behavior.
- `MES-Generic-Behavior-Horsefly`: Basic standoff harassment behavior for gunships.

---

## 5. Token Matrix & Scope (`IdsReplacer.cs`)

| Token | Replaced With | Context Source | Supported Environments |
| :--- | :--- | :--- | :--- |
| `{Faction}` | Initial NPC faction tag (e.g. `GAALSIEN`) | `npcData.InitialFaction` | RivalAI Grid Triggers only |
| `{SpawnGroupName}` | Name of the spawning spawn group | Spawning spawn group | RivalAI Grid Triggers only |
| `{SpawnGroupNameTruncated}` | Same as `{SpawnGroupName}` with a trailing `_SpawnGroup` suffix stripped | Spawning spawn group | RivalAI Grid Triggers only |
| `{Position}` | Formatted `{X:... Y:... Z:...}` coordinates | Remote Control block position | RivalAI Grid Triggers only, and only where the call site actually passes a position — a few don't, in which case it silently resolves to `{X:0 Y:0 Z:0}` instead of failing |
| `{EventInstance}` | Unique ID of spawning event instance | `npcData.EventInstanceId` | RivalAI Grid Triggers only |
| `{CustomVariablesName}` | `npcData.CustomVariablesName`, copied from the SpawnGroup's own `CustomVariablesName` field at spawn | `ImprovedSpawnGroup.CustomVariablesName` | **[HARD] Dead in the current build**: no tag parser anywhere sets `ImprovedSpawnGroup.CustomVariablesName` (verified — no `TagParse.*Check(tag, ref CustomVariablesName)` exists in `ImprovedSpawnGroup.cs`). It is permanently `""`, so this token always resolves to an empty string. Do not rely on it. |
| `{<CustomStringKey>}` | Value set by `[CustomStrings:Key,Value]` (paired with `[SetCustomStrings:true]`) | `npcData.CustomStrings` | RivalAI Grid Triggers only |
| `{<CustomCounterKey>}` | Value set by `[CustomCountersVariables:Key,Value]` (paired with `[SetCustomCountersVariables:true]`) | `npcData.CustomCountersVariables` | RivalAI Grid Triggers only |
| `{<SandboxVarKey>}` | Value of session sandbox variable (`MyAPIUtilities.Static.Variables` — the SE engine's own store, not MES-specific; also visible to PB scripts and other mods) | `MyAPIGateway.Utilities.GetVariable` | RivalAI; in MES Events only where the event code calls `IdsReplacer` (sandbox-variable set keys/values, GPS descriptions, zone names, `[DebugChatMessage:]`). **Not** in event `[ChatData:]` chat (`EventBroadcastSystem.cs` never calls it) |
| `{PlayerName}` | Target/detected player's name | `BroadcastSystem.cs` / `EventBroadcastSystem.cs` | RivalAI Chat & MES Event Chat (the only placeholder event chat replaces) |
| `{GridName}` | CustomName of the grid holding the NPC's own Remote Control (a subgrid's name if the RC sits on a subgrid), not the target's grid. Replaced in the chat text, `Author` and `GPSLabel` | `BroadcastSystem.cs` (`RemoteControl.SlimBlock.CubeGrid.CustomName`) | RivalAI Chat only |
| `{AntennaName}` | HUD text of the NPC's highest-range broadcasting antenna; empty when `[IgnoreAntennaRequirement:true]` or `[SendToAllOnlinePlayers:true]` (no antenna scan). Replaced in the chat text, `Author` and `GPSLabel` | `BroadcastSystem.cs` (`HighestAntennaRangeName`) | RivalAI Chat only |
| `{PlayerFactionName}` | Receiving player's faction name, or `Unaffiliated` | `BroadcastSystem.cs` | RivalAI Chat text only |
| `{GPS}` | GPS coordinates of the NPC grid, named with `[GPSLabel:]`; the player also gets the GPS marker | `BroadcastSystem.cs:205` | RivalAI Chat text only |
| `{OriginalName}` | The grid's random name from `[UseRandomNameGenerator:true]` without `[RandomGridNamePrefix:]` (`Npc.FriendlyName`) | `BroadcastSystem.cs` | RivalAI Chat `Author` only |
| `{FactionTag}` | Faction tag of the NPC sending the command | `CommandHelper.cs` | `[CommandCode:]` of a Command profile only |
| `{PlayerRelation}` | Not text: written as the whole `[Color:]` value, it picks `Red` (reputation -501 or lower), `White` (-500 to 499) or `Green` (500+) from the receiving player's reputation with the NPC's faction | `BroadcastSystem.cs:224` | RivalAI Chat `Color` only |

### Text Variables `{Type.Name}` (master `746687d`, fixes to `82d371a`, not released yet)
**[HARD]** (`Helpers/TextVariableHelper.cs`, `Files/TextComponentCollection.cs`) A second token syntax, run by every `IdsReplacer.ReplaceId` call site above and by `RandomNameGenerator.CreateRandomNameFromPattern` (grid names, chat author names, antenna HUD text, chat text):
- `{Pattern.<Collection>}`: a weighted random entry from `Data\TextComponentCollections\<Collection>.xml` (root `<TextComponentCollection>`, entries `<TextComponent Text="..." Weight="100"/>`). MES ships `GoodAdjectives`, `NeutralAdjectives`, `BadAdjectives`, `FunnyAdjectives`, `ColorAdjectives`, `GoodNouns`, `NeutralNouns`, `BadNouns`, `FunnyNouns`, `AuthorityNouns`, `MilitaryNouns`, `BaddieNouns`, `ExplorerNouns`, `JobNouns`, `BirdNouns`, `AnimalNouns`, `FishNouns`, `InsectNouns`, `Surnames`, `NatoLetter`, `GreekLetter`, `RandomLetter`, `RandomNumber`, `RandomChar`. A mod adds its own by shipping the same folder; the first mod in session load order with that file name wins, and the result is cached for the session (`ProfileManager.cs:954`). The marker is `{Pattern.`, singular (the commit message says `Patterns`).
- `{NPC.SpawnGroupName}`, `{NPC.SpawnGroupNameTruncated}`, `{NPC.Faction}`, `{NPC.EventInstanceId}`, `{NPC.CustomVariablesName}`, `{NPC.Position}` (the Remote Control's position), `{CustomString.<Key>}`, `{CustomCounterVariable.<Key>}`, `{CustomVector3D.<Key>}`: need NPC data, so like the old tokens they resolve only from RivalAI, never in Events.
- `{SandboxVariable.<Key>}`: works with or without NPC data.
- `{RouteNav.<Name>}` (master `e5007c3`): only in node and route ID tags (`route_navigation.md` §3).
- **A string holding any new marker skips the old syntax entirely (by design, per Enenra 2026-12-19)** (`IdsReplacer.cs:23`, `RandomNameGenerator.cs:982`): `{Faction}` next to `{NPC.Position}` prints literally. Don't mix the two in one string — use `{NPC.Faction}` with the new system. Old strings without a new marker behave as before.
- Each token is replaced inside a `while (Contains)` loop (`TextVariableHelper.cs:25-150`). From master `a50db60` (not released yet) the match is a plain case-insensitive text search (`:174-186`), so any key works; on `746687d`-`2fb93d0` it was a regex built from the unescaped token: a key with `+`, `*` or `?` looped forever (server hang), one with `(` or `[` threw. From `352b8de` a variable whose value is null is skipped. **A value that contains its own token looped forever up to `352b8de`** (that commit's guard looked for the token plus a second `}` and never fired). **Fixed in master `82d371a`** (not released yet): each key's loop stops after 100 replacements, and a value exactly equal to its own token is written without its braces (`:177`). A value holding its token plus other text no longer hangs but grows into 100 nested copies, so still keep values free of `{...}` tokens. The `'s` → `'` possessive fix after a value ending in `s` applies from `a50db60` (it discarded its result before) and rewrites the first `<value>'s` anywhere in the string.
- Only `{Pattern.X}` names load a collection file from `a50db60`; before, every `{Type.X}` token in a string scanned every mod for `TextComponentCollections\X.xml`. A missing collection is never cached, so a misspelled `{Pattern.X}` rescans all mods on every string (`ProfileManager.cs:954-985`).
- Event `[ChatData:]` chat calls neither helper, so neither syntax resolves there (rule 1).

### Critical Token Rules
1. **[HARD] MES Events Pass `npcData = null`**: `{Faction}`, `{SpawnGroupName}`, `{SpawnGroupNameTruncated}`, `{EventInstance}`, `{CustomVariablesName}`, `{Position}`, `{<CustomStringKey>}`, and `{<CustomCounterKey>}` **never resolve in MES Events**. Event chat (`[ChatData:]`, `EventBroadcastSystem.cs:113`) replaces only `{PlayerName}` (`{GPS}` prints literally), so a chat profile that shows `{Faction}` from a RivalAI action prints it literally from an event; use one chat profile per faction, `[UseChatOverrideMessage:true]` + `[ChatOverrideMessage:]` per faction, or send the chat from a RivalAI trigger. `{<SandboxVarKey>}` resolves only in the event fields that call `IdsReplacer` (see the table). **One narrow exception**: an `[MES Event Action]` with `[SpawnEncounter:true]` replaces `{Faction}` in the **`[SpawnGroups:]` list of the `[RivalAI Spawn]` profile that `[SpawnData:]` names** (not in the `[SpawnData:]` value itself), with the index-matched `[SpawnFactionTags:]` entry, via a bespoke `string.Replace()` in `EventActionExecution.cs`; `[SpawnReplaceKeys:]`/`[SpawnReplaceValues:]` are applied to the same list.
2. **[HARD] Profile SubtypeIds Resolve Statically**: Putting tokens in profile-name references (e.g. `[Actions:MyAction-{Faction}]`, and likewise `[Triggers:]`, `[Conditions:]`, `[TriggerGroups:]`, `[ManipulationProfiles:]`, `[LootProfiles:]`, `[ContainerTypes:]`) **fails to find the profile, in every context**. There is no substitution mechanism for these tags at all. Token replacement only runs on dynamic runtime parameters (Command codes, Zone names, GPS names, Chat text, LCD text, Sandbox variables) and on the specific fields listed in §6 below.
3. **[HARD] No Rival Faction Token**: `{Faction}` always resolves to the NPC's *own* faction. There is no `{RivalFaction}` token.
4. **[HARD] Tokens in Pre-Spawn Faction Tags Never Resolve**: `[FactionOwner:]`, `[FactionOverride:]`, and `[SpawnFactionTags:]` evaluate before any grid exists (`NpcData == null`). `IdsReplacer` does not run; tokens cause a literal string lookup in session factions that fails, permanently breaking spawning.
5. **[HARD] `TrueSandboxBooleans` / `FalseSandboxBooleans` Are Not Symmetric**: on a `[RivalAI Condition]`, `TrueSandboxBooleans` resolves `{Faction}`/`{SpawnGroupName}` via its own hand-rolled replace (`ConditionProfile.cs`); `FalseSandboxBooleans` has **no** token substitution at all — the value goes straight to the sandbox-variable lookup literally.
6. **[HARD] Several fields exist on both a RivalAI-side profile and an MES-Event-side profile with the same tag name but asymmetric token support** — `[ToggleEventTags:]`/`[ToggleEventIds:]`, `[ResetEventCooldownTags:]`/`[ResetEventCooldownIds:]`, and `[Waypoint:]` on a Spawner. See §6 below for the full rundown; this is a distinct, separate mechanism from the string-Tag broadcast system but shares the same dual-context trap.

---

## 6. String-Tag Broadcast System

A separate mechanism from ordinary SubtypeId lookups (§2-4 above): instead of naming one specific profile, a tag-consuming field names a *label*, and every Trigger or Event profile that declares a matching `[Tags:Value]` is acted on at once. Many profiles are meant to share one tag on purpose so a single broadcast affects all of them — unlike SubtypeIds, a repeated `[Tags:]` value across profiles is correct, not a duplicate-definition bug.

### A. Two Independent Pools
`[Tags:Value]` means something different depending on where it's declared — there is no single "Tags" namespace:
- **Trigger tags**: declared on a `[RivalAI Trigger]`/`[MES AI Trigger]` profile (`TriggerProfile.Tags`).
- **Event tags**: declared on a `[MES Event]` profile (`EventProfile.Tags`).

A tag declared on a Trigger **never** matches anything in the Event system, and vice versa, even with identical spelling — confirmed separate `List<string>` fields on separate classes, checked by separate consumer code paths. Matching everywhere is exact, ordinal (**case-sensitive**) `List<string>.Contains()` — never fuzzy, never logged on a zero-match (a tag broadcast that matches nothing fails completely silently).

### B. Tag-Consuming Fields

| Tag | Master Gate | Matches Pool | Declared On | Token-Resolves |
| :--- | :--- | :--- | :--- | :--- |
| `[ManuallyActivatedTriggerTags:]` (+ SubtypeId sibling `[ManuallyActivatedTriggerNames:]`) | `[ManuallyActivateTrigger:true]` | Trigger | `[RivalAI Action]`/`[MES AI Action]` only | Yes |
| `[EnableTriggerTags:]` (+ `[EnableTriggerNames:]`, alias `[EnableTriggerIds:]`) | `[EnableTriggers:true]` | Trigger | `[RivalAI Action]`/`[MES AI Action]` only | Yes |
| `[DisableTriggerTags:]` (+ `[DisableTriggerNames:]`, alias `[DisableTriggerIds:]`) | `[DisableTriggers:true]` | Trigger | `[RivalAI Action]`/`[MES AI Action]` only | Yes |
| `[ResetTriggerCooldownTags:]` (+ `[ResetTriggerCooldownNames:]`) | `[ResetCooldownTimeOfTriggers:true]` | Trigger | `[RivalAI Action]`/`[MES AI Action]` only | Yes |
| `[ActivateEventTags:]` (+ `[ActivateEventIds:]`) | `[ActivateEvent:true]` | Event | `[RivalAI Action]`/`[MES AI Action]` only (no Event-side equivalent) | Yes |
| `[ToggleEventTags:]` (+ `[ToggleEventIds:]`) | `[ToggleEvents:true]` | Event | **Both** `[RivalAI Action]`/`[MES AI Action]` **and** `[MES Event Action]` | **Only from the RivalAI/MES AI Action side** — see §C |
| `[ResetEventCooldownTags:]` (+ `[ResetEventCooldownIds:]`) | `[ResetCooldownTimeOfEvents:true]` | Event | **Both** `[RivalAI Action]`/`[MES AI Action]` **and** `[MES Event Action]` | **Only from the RivalAI/MES AI Action side** — see §C |
| `[IncreaseRunCountEventTags:]` (+ `[IncreaseRunCountEventIds:]`) | `[IncreaseRunCountOfEvents:true]` | Event | `[MES Event Action]` only (no RivalAI-side equivalent) | No |

`Enable`/`DisableTriggerNames` and their `...Ids` alias tags write to the exact same underlying list — confirmed both keys route to the same field in the tag-parse dictionary. Use whichever spelling; they are not different tags.

### C. [HARD] The `ToggleEventTags` / `ResetEventCooldownTags` Dual-Context Trap
`[ToggleEventTags:]`, `[ToggleEventIds:]`, `[ResetEventCooldownTags:]`, and `[ResetEventCooldownIds:]` are declared on **two separate C# classes** that happen to share the same field names: `ActionReferenceProfile.cs` (RivalAI/MES AI Action, processed by `ActionSystem.cs` with live `NpcData`) and `EventActionReference.cs` (MES Event Action, processed by `EventActionExecution.cs` with `npcData = null`). Same tag, same master gate, same behavior — except tokens only resolve on the RivalAI/MES AI Action side; the exact same field used inside an `[MES Event Action]` never resolves a token, since `EventActionExecution.cs` calls the shared toggle/reset methods directly with the raw, unresolved list. If a token isn't resolving where you expect it to, check which profile type the field is actually declared on.

`[Waypoint:Value]` (paired with `[UseWaypoint:true]`) on a Spawner has the identical trap for a different reason: it's declared on the shared `SpawnProfile` class, usable from a Spawner on either `[Spawner:]` (RivalAI) or `[SpawnData:]` (MES Event) — both route through `BehaviorSpawnHelper.BehaviorSpawnRequest`. The RivalAI path sets `spawner.ParentBehavior` before calling it; the Event path never sets it, so it stays `null`, and the token-resolving call (`IdsReplacer.ReplaceId(_currentSpawn.ParentBehavior?.CurrentGrid?.Npc ?? null, ...)`) falls to the null-npcData branch — only sandbox variables resolve there.

### D. [HARD] Trigger Tags Are Grid-Scoped, Event Tags Global — the TriggerGroups Overhead Trade-off
The Trigger-pool fields search only the **current grid's own, already-loaded** Trigger lists; the Event-pool fields (`ActivateEventTags`, `ToggleEventTags`, `ResetEventCooldownTags`, `IncreaseRunCountEventTags`) search the global `EventManager.EventsList` and reach every valid Event with the tag (`EventActionExecution.cs:939-1040`, `ActionSystem.cs:2525`). `[ActivateEvent:true]` runs the Events' actions at once, skipping their conditions, cooldown and enabled state. `ManuallyActivatedTriggerTags` searches that grid's `Triggers` + `CompromisedTriggers`; `Enable`/`Disable`/`ResetTriggerCooldownTags` search all four (`Triggers`, `DamageTriggers`, `CommandTriggers`, `CompromisedTriggers`) via `TriggerSystem.ToggleTagTriggers()`. All four lists are populated exclusively by that grid's own Behavior parsing `[Triggers:]`/`[TriggerGroups:]` at load. A Trigger never attached to this specific grid's Behavior is simply out of scope, permanently, for that grid.

Consequence: a "universal" Action meant to tag-broadcast across many faction/encounter-type Trigger variants (via `{Faction}`/`{<CustomStringKey>}` tokens in the tag value) still requires **every** variant to be individually attached to any Behavior that might need it — almost always via one `[TriggerGroups:Value]` bundling all of them, since `[TriggerGroups:]` just calls `AddTrigger()` once per contained Trigger onto every grid that loads it (no lazy/deferred loading). The tag system removes the need to write N separate broadcasts (one shared, tokenized line instead); it does not remove the need for N Trigger variants to exist and be loaded.

This is not a meaningful runtime cost even for a large bundle: `TriggerSystem.ProcessTriggerWatchers()` (the per-tick condition-check loop) is throttled to run at most every 500ms, and a `[Type:Manual]` Trigger — what every tag-broadcast target should be — has no matching case in that function's per-type branch chain, so an idle one costs a handful of skipped string comparisons twice a second and nothing else. The real cost is file/authoring bulk and a one-time per-grid deserialization at spawn proportional to bundle size, not an ongoing tick-rate problem.

