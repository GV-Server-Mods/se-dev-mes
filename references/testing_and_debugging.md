# In-Game Testing & Debugging Procedures for MES Encounters

How to test an NPC mod built on MES, and how an agent writes a test procedure the mod author can follow in game. Command details are in `diagnostics_and_troubleshooting.md` §2; error signatures in its §4.

**Verified against**: MES `bc71965` (2.75.02), `Sync/ChatMessage.cs`, `Logging/LoggerTools.cs`, `Spawning/SpawnRequest.cs`, `Spawning/SpawnConditions.cs`. **[HARD]** = read in source. **[SOFT]** = field practice.

---

## 1. Rules for writing a test procedure

Work down this ladder. Only go to the next rung when the current one cannot explain the problem.

1. **Visual checks** with admin debug commands (§3).
2. **Debug chat messages** added to the profiles under test (§4).
3. **Logs** (§5). Second to last: logs are long, slow to read, and need the tester to copy buffers out.
4. **Debug lines injected into the local MES copy** (§6). Last resort, but valid: it has found real MES bugs.

Every procedure the agent writes must follow these rules:

- **Steps the tester can actually do**: chat commands, flying or walking to a spot, approaching, shooting or damaging the NPC, saving and reloading the world, editing the mod's `.sbc` files. **Never** ask them to paste text or scripts into a Remote Control or other block, edit a block's Custom Data, or run a programmable block to "inspect" MES.
- **Checks the tester can actually see**: how the grid moves, chat lines, `/MES.Debug.DrawPaths` lines, zone spheres, GPS markers, the clipboard text from `/MES.IGGB` and the other `/MES.Info.*` commands, and block states shown in the terminal (on/off, owner). **Never** ask them to look for HUD elements, markers or values that MES does not show to a player.
- **Exact commands, in order**, with where to stand, what to do, what to expect, and what each result means.
- **Spawn the NPC with MES, never from a blueprint or a pasted prefab.** A pasted grid does not go through the spawner, so it skips the spawn conditions, manipulation, faction ownership and the NPC data the behavior relies on; whatever it does says nothing about the real encounter.
- **One change per test cycle.** MES reads its profiles when the world loads, so after editing an `.sbc`: save, quit to the main menu, and load the world again (dedicated server: restart). After changing a prefab, delete its `.sbcB5` (`diagnostics_and_troubleshooting.md` §4.7).
- **Confirm the change is in the game before handing over a test.** A mod built from a project (MDK2, a deploy script) only reaches the game after a build; check the deployed copy in `%AppData%\SpaceEngineers\Mods\<mod>` for the new tag or profile, or a test runs on the old files. A local MES clone used as the mod is live without a build.
- **Clean up between runs**: `/MES.Debug.RemoveAllNpcs` removes every grid that is mostly NPC-owned and passes MES's basic cleanup checks (Keen economy stations are kept). **[HARD]** It keeps, with everything linked to it, any grid from a spawn group with `[IgnoreCleanupRules:true]`, any grid with `[NPC-IGNORE]` in its name and any grid with player-owned blocks (`Cleaning.BasicCleanupChecks`), though the notice still says `Removing All Fully NPC Owned Grids`; remove an `[IgnoreCleanupRules:true]` grid with `DeleteGrid`. `/MES.Debug.DeleteGrid` removes the grid under your crosshair (within 10 km) and every grid linked to it, wheels and rotor tops included (`Cleaning.RemoveGrid`).

---

## 2. Make the test NPC spawnable on demand **[HARD]**

`/MES.Spawn.<Type>.<SpawnGroupName>` (or a shortcut below) spawns that one group at the tester's position. It runs as an **admin spawn** (`ChatMessage.ProcessSpawn` -> `SpawnRequest.CalculateSpawn(..., forceSpawn: false, adminSpawn: true, ...)`):

- It **skips** spawn timeouts and the global NPC cap (`MaxGlobalNpcGrids`).
- It **still checks** every other condition of the spawn group at the tester's position: spawn type, planet and altitude, threat, zones, faction, sandbox variables and the rest. Stand where a natural spawn would be allowed. **[HARD]** From MES 2.77.01 (`aacf239`) its threat check counts every player's grids in range, while a natural spawn and `/MES.GTS` count only the triggering player's own, faction and `Friends` grids ([`spawning_and_conditions.md`](spawning_and_conditions.md) §3C), so near other players' grids an admin spawn can pass or fail a threat condition the natural spawn would not.
- The spawn group name is split on `.`, so a name containing a dot cannot be spawned this way.

**The spawn group needs a conditions profile with the matching spawn type**, or the debug log says `SpawnGroup SpawnType(s) Not Matched.` and nothing spawns (`SpawnConditions.SpawningTypeAllowedForGroup`):

| Command (shortcut) | Conditions tag that must be `true` |
| :--- | :--- |
| `/MES.Spawn.SpaceCargoShip` (`/MES.SSCS`) | `[SpaceCargoShip:true]` (`[LunarCargoShip:true]` near moons) |
| `/MES.Spawn.PlanetaryCargoShip` (`/MES.SPCS`) | `[AtmosphericCargoShip:true]` with the player at or below `PlayerSurfaceAltitude` (Planetary Cargo Ships config, default 6,000 m) above the surface; `[GravityCargoShip:true]` when the player is higher and still in gravity, atmosphere or not (`EnvironmentEvaluation.cs:325-326`). There is no `PlanetaryCargoShip` conditions tag. |
| `/MES.Spawn.PlanetaryInstallation` (`/MES.SPI`) | `[PlanetaryInstallation:true]` |
| `/MES.Spawn.RandomEncounter` (`/MES.SRE`) | `[SpaceRandomEncounter:true]` |
| `/MES.Spawn.BossEncounter` (`/MES.SBE`) | `[BossEncounterSpace:true]`, `[BossEncounterAtmo:true]` or `[BossEncounterAny:true]`, for where the tester stands |
| `/MES.Spawn.DroneEncounter` (`/MES.SDE`) | `[DroneEncounter:true]` |
| `/MES.Spawn.Creature` (`/MES.SC`) | `[CreatureSpawn:true]` |

- **Static encounters: `/MES.Spawn.StaticEncounter.<SpawnGroupName>`** (`/MES.SSE`; 2.75.03+, `a1895d9`, PR #447) spawns a static encounter that hasn't spawned yet at its own trigger coordinates, whatever your distance, through the normal static spawn checks, so a spawn group whose conditions fail still doesn't spawn (the reply says the request was sent). With no name, or a name with no pending static encounter, it replies `Static Encounter Not Found Or Already Spawned: <name>`; a second run after it spawned gets that reply. Up to 2.75.02 `ProcessSpawn` had no `StaticEncounter` case and only answered `No Spawning Type From Chat`: fly to its coordinates instead. To respawn one, use `/MES.Debug.ResetThisStaticEncounters.<SpawnGroupName>` or `/MES.Debug.ResetStaticEncounters` (`diagnostics_and_troubleshooting.md` §2D).
- **NPCs normally spawned by something else** (a `[RivalAI Spawn]` profile, an event, a store purchase) still need a spawn type to be tested alone. Add a test-only conditions profile to the group, e.g. `[SpawnConditionsProfiles:MyGroup-Conditions,MyGroup-TestConditions]`, where the test profile sets the spawn type plus `[AdminSpawnOnly:true]` so it never passes for a natural spawn. Each conditions profile is checked on its own and the one that passes is the one used for the spawn (`spawning_and_conditions.md` §2, inline profiles; `/MES.IGGD` shows its `ConditionIndex`), so copy into the test profile every placement and faction tag the real profile uses (`[FactionOwner:]`, `[PlanetaryInstallationType:]`, ...).
- **`[AdminSpawnOnly:true]` doesn't keep a group out of a random admin spawn** [HARD]. A spawn command with no group name (`/MES.SPI`, `/MES.SDE`, ...) is an admin spawn too: `ChatMessage.cs` passes `adminSpawn: true` either way, and the name only narrows the eligible list. MES has no tag that allows a group only when it is named. `Frequency` counts as well: each group gets `round(Frequency x 10)` slots in the random pick (`SpawnGroupManager.cs`), so a test group at 1.0 gets ten slots against four for a real group at 0.4. To keep test groups out of random admin spawns:
  - Gate their test conditions on a sandbox boolean (`[SandboxVariables:MyMod_TestSpawns]`). Set it with `/MES.Debug.ChangeBool.MyMod_TestSpawns.true` for a test session and `.false` after. The check runs for admin spawns.
  - Give them `Frequency` 0.1 (one slot), so a random pick rarely gets one while the gate is on. Don't go lower: below 0.05 the group rounds to no slots and never spawns, not even by name.
- **Test files must never be empty.** A 0-byte `.sbc` stops the whole world from loading (`diagnostics_and_troubleshooting.md` §4.16). Run `scripts/audit_sbc.ps1` before loading. Remove the test profiles before release, or keep them `[AdminSpawnOnly:true]` and behind the gate above.
- **Area limits need a type with an area** [HARD]. Drones and creatures have no area radius (`Settings.GetSpawnAreaRadius` returns -1), so `MaxShipsPerArea` never stops them. Test an area limit with a cargo ship, installation, random or boss encounter.
- **Spawning next to your own grids** [HARD]: admin spawns still check the distance from other grids (`MinimumSpawnDistanceFromOtherGrids` for installations, `MinSpawnDistFromEntities` for planetary cargo ships, `MinDistanceFromOtherEntities` for random encounters and drone encounters, in each type's config — note `Config-ConfigDroneEncounters.xml`, up to 2.77.00 drone encounters only enforce it when the voxel ray also hits a voxel box, MES #380; from 2.77.01 (PR #486) they always enforce it, against the admin's own vehicle too; `spawning_and_conditions.md` §3B). `[SkipGridSpawnChecks:true]` in the test conditions profile skips them, and the grid checks along cargo ship paths.
- **Nothing spawned?** Check in this order: the chat reply (`No Spawning Type From Chat` = wrong type word); `/MES.GESAP` at the spot (lists the groups eligible here for natural spawns, so it also applies timeouts); then the spawn log (§5).

---

## 3. Visual checks first **[HARD]**

Look at the grid (crosshair on it, within 10 km) for the `/MES.Info.*` grid commands. Each copies its report to the clipboard; the tester pastes it to the agent.

| Question | Command | What to look for |
| :--- | :--- | :--- |
| Did the AI attach at all? | `/MES.IGGB` | `Grid Does Not Have Registered Behavior` means no behavior: check the Remote Control (`diagnostics_and_troubleshooting.md` §4.8), then the `BehaviorSetup` log. Otherwise read the behavior, subclass, mode and autopilot profile. |
| Which trigger state, which autopilot mode? | `/MES.IGGB` | Trigger list with cooldowns and use state (`Name :: Enabled/Disabled :: uses / MaxActions`). **[HARD]** A trigger that reached `[MaxActions:]` reads `Disabled :: 1 / 1`: its next check sets `UseTrigger` false (`TriggerProfile.ValidateTrigger`), so expect Disabled, not Enabled, for a spent one-shot. AutoPilot section with `Forward Thrust Mode` (`Brake To Desired Speed`, `Current Dist / Stop Dist`). |
| Where is it trying to go? | `/MES.Debug.DrawPaths` (toggle) | Green current waypoint, cyan offset (attack-run line-up, escort slot), magenta planet pathing, red/orange collision evasion. Singleplayer or the hosting machine. |
| Zones, KPLs | `/MES.Debug.ShowAllZones`, `/MES.Debug.ShowZone.<PublicName>` | Sphere and GPS for each active zone. Only one KPL is drawn at a time. |
| How was it spawned? | `/MES.IGGD` | The grid's NpcData: `SpawnType`, `SpawnGroupName`, `ConditionIndex` (which conditions profile was used, 0 = the spawn group's own Description), `BehaviorName`, `InitialFaction`, `DespawnAttempts` (from 2.75.03 one count per linked grid). |
| Can it spawn here? | `/MES.GESAP` | Eligible spawn groups at this position; from MES 2.76.00 also each spawner's area count and time to its next spawn check (`diagnostics_and_troubleshooting.md` §2C). |
| Threat score here | `/MES.GTS.<meters>` | Compare with the group's threat conditions, at its `[ThreatLevelCheckRange:]` (range read from 2.77.01, `c8822a6`; 2.77.00 always uses 5000 m). |
| Which NPCs exist? | `/MES.Info.GetActiveNpcs` | Every NPC grid MES tracks, by ownership class (from MES 2.76.00 with each grid's linked grids). |

To **change** state for a test, use `/MES.Debug.ChangeBool.<Name>.<true|false>` and `/MES.Debug.ChangeCounter.<Name>.<Amount>` (adds, does not set) for sandbox variables, and `/MES.Debug.CreateKPL.<Faction>.<Radius>.<Minutes>.<MaxEncounters>.<MinThreat>` for a KPL at your position. Natural spawns blocked by a spawn timeout from earlier runs: `/MES.Debug.ClearTimeoutsAtPosition` (or `ClearAllTimeouts`). A world config field (a timer, a weapon setting) changes with `/MES.Settings.<Config>.<Field>.<Value>`, saved at once with no reload, whole numbers and booleans only; reputation has no working set command (`diagnostics_and_troubleshooting.md` §2F).

---

## 4. Debug chat messages second **[HARD]**

Add a debug message to the profiles under test, so the chat shows each step as it happens.

- **RivalAI**: `[DebugMessage:<text>]` in a `[RivalAI Action]`. **[HARD]** It replaces only the NPC-data tokens (`{SpawnGroupName}`, `{SpawnGroupNameTruncated}`, `{Faction}` = the spawn faction, `{EventInstance}`, `{CustomVariablesName}`, `{Position}`) and keys set with `[SetCustomCountersVariables:true]` + `[CustomCountersVariables:Key,Value]` (`ActionSystem.cs:3124-3140`). Trigger counters (`[IncreaseCounters:]`, `[SetCounters:]`) and booleans print as written. The chat sender is the grid's name, so grids of one prefab look identical: put a step label in the text. A trigger runs every action in its `[Actions:]` list by default (`[ActionExecution:All]`), so a separate debug action can be added to a trigger's list without editing its real action.
- **Events**: `[DebugChatMessage:<text>]` or `[DebugHudMessage:<text>]` in a `[MES Event Action]`.
- **Make the message say which step fired**: `[DebugMessage:STEP 3 patrol return | Kills {Kills}]`. One message per trigger in the chain shows where the chain stops.
- A trigger that never prints: its type check or a condition fails, or it is on cooldown, disabled, or used up (`[MaxActions:]`). Check it in `/MES.IGGB` before turning on logs.
- **Remove every debug tag before release** (`diagnostics_and_troubleshooting.md` §1C): they message every player on the server.

---

## 5. Logs second to last **[HARD]**

1. Pick the debug types for the symptom (`diagnostics_and_troubleshooting.md` §2A-B for the full list):

   | Symptom | Turn on |
   | :--- | :--- |
   | Does not spawn, wrong group or place | `/MES.SpawnDebug.SpawnGroup.true`, `/MES.SpawnDebug.Spawning.true` (zones: `.Zone`) |
   | Spawns without AI | `/MES.BehaviorDebug.BehaviorSetup.true` |
   | Trigger or action does not fire | `/MES.BehaviorDebug.Trigger.true`, `.Condition.true`, `.Action.true` |
   | Commands between grids | `/MES.BehaviorDebug.Command.true` |
   | Targets, weapons | `/MES.BehaviorDebug.TargetAcquisition.true`, `.TargetEvaluation.true`, `.Weapon.true` |
   | Despawn or cleanup | `/MES.BehaviorDebug.Despawn.true`, `/MES.SpawnDebug.CleanUp.true` |

2. Reproduce once, then copy each buffer you turned on: `/MES.IGLSD.<Type>` (spawn) and `/MES.IGLBD.<Type>` (behavior). The `<Type>` is required, and each type has its own buffer. On a dedicated server these two commands copy nothing; use the game log (next step), turned on before you reproduce.
3. For long or intermittent problems, also send everything to the game log with `/MES.SpawnDebug.GameLog.true` / `/MES.BehaviorDebug.GameLog.true`, and point the agent at `%AppData%\SpaceEngineers\SpaceEngineers*.log` (dedicated server: the instance's `SpaceEngineersDedicated*.log`). Search it for the signatures in `diagnostics_and_troubleshooting.md` §4 and for `MOD SKIPPED`, `Exception`, `Could not parse tag`.
4. Turn every debug type off again (`.false`) after the test.
5. **Targeting logs don't name the grid doing the rating.** Each `Evaluating Target: X using profile P` line names the target and the profile; work out the rater from `P` (a faction copy of a profile, or an `-Override` profile for a forced target).
6. **To explain a relation result, read the save.** `scripts/save_relations.py <world>\Sandbox.sbc` prints the faction-to-faction relations (what turrets use, and MES for NPC-vs-NPC from 2.75.03) and each faction's members' reputation with every other faction (what MES used for NPC-vs-NPC up to 2.75.02, and still uses when an NPC rates a player), from `<MyObjectBuilder_FactionRelation>` and `<MyObjectBuilder_PlayerFactionRelation>`. The save only changes when the world is saved.

---

## 6. Last resort: debug lines in the local MES copy **[HARD]**

Use this when the logs show the wrong result but not why, and the cause may be MES itself. Singleplayer test world only; never on a live server.

1. **Get the source as a local mod**: clone MES (MeridiusIX/Modular-Encounters-Systems) to `%AppData%\SpaceEngineers\Mods\Modular-Encounters-Systems`. In the test world's mod list, remove the Workshop MES and add the local one. Record the commit (`git -C <path> log -1 --oneline`) so findings can be quoted against it.
2. **Read the code path first** and put the line at the decision you doubt, printing its inputs (the condition values, the distance, the flag), not just "reached here".
3. **Write through MES's own loggers** so the line follows the debug switches:
   ```csharp
   BehaviorLogger.Write("[DBG] TargetFar: hasTarget=" + hasTarget + " dist=" + dist, BehaviorDebugEnum.Dev);
   SpawnLogger.Write("[DBG] conditions " + conditions.ProfileSubtypeId, SpawnerDebugEnum.Dev);
   ```
   then `/MES.BehaviorDebug.Dev.true` (or `/MES.SpawnDebug.Dev.true`) plus `GameLog`. `MyLog.Default.WriteLine("[DBG] ...")` always writes to the game log. Mod scripts compile as C# 6 against the ModAPI whitelist (see the `se-mod-performance` skill); a compile error is logged at world load and MES does not run at all.
4. **Reload the world** after each change (scripts compile at load), reproduce, and search the log for `[DBG]`.
5. **Revert when done**: `git -C <path> checkout -- .` (or `stash`), and switch the test world back to the Workshop MES. Never ship instrumented MES.
6. **Confirmed MES bug?** Use the `se-dev-mes-contributing` skill to report it upstream, and add the caveat to this skill.

---

## 7. Test checklists by feature **[SOFT]**

Each line: what to do, then what to check. Start every run with the spawn command from §2.

- **Spawn group**: spawn it; check placement, faction (`/MES.IGGD`), manipulation (block replacement, dereliction, loot). Then walk away past the despawn distance and check it despawns.
- **Behavior and triggers**: `/MES.IGGB` for the starting subclass; cause each event (approach, shoot, damage, lose target) and watch the debug messages from §4 fire in order.
- **Autopilot and aircraft**: `/MES.Debug.DrawPaths` on; watch one full patrol leg and one attack run; `/MES.IGGB` during an overshoot for `Forward Thrust Mode` (`aircraft_behaviors_and_tuning.md` §1 and §6).
- **Commands, parents and escorts**: spawn the parent, let it spawn or call its children; debug messages on the sender's and receiver's `CommandReceived` triggers; destroy the parent (`/MES.Debug.DeleteGrid`) and check the children's reaction.
- **Zones and KPLs**: `/MES.Debug.ShowAllZones` before and after the action that changes the zone; set the sandbox state with `/MES.Debug.ChangeBool` / `ChangeCounter` to test each branch.
- **Persistence**: save, reload, and repeat the checks above. Counters, KPLs, `ParentId` and trigger state must survive; NPC thrusters must still work (`diagnostics_and_troubleshooting.md` §15).
- **Despawn and cleanup**: trigger the despawn path the encounter uses (`[DespawnTypeFromSpawner:]`, `behaviors_and_autopilot.md` §9); check every subgrid is gone (wheels, rotors). Up to MES 2.75.02 a ship with 12 or more grids loses only its first 11 (MES #412, fixed in 2.75.03, `diagnostics_and_troubleshooting.md` §4.17).
- **Storage on a spawned grid or block** [HARD]: the game saves only the mod storage keys that a loaded mod registers in its `EntityComponents.sbc`, and logs `Not saving ModStorageComponent GUID: <guid>, not claimed` for the rest (SE `MyModStorageComponent`). To check that a prefab's storage survives the spawn, add a marker under a key MES registers but reads only on planets, `MesTemporaryPlanetKey` `8823361C-E6A4-4BD6-8F1D-3C935D9D4AA7` (`StorageTools.cs`), to the prefab grid's storage; spawn it, save, and search the save's `SANDBOX_0_0_0_.sbs` for the key.

---

## 8. Automated tests

An automated test tool runs scenarios in the game's own engine without a player: check a behavior, trigger or waypoint there before asking a tester to watch it in game.
One example is [SETestKit](https://github.com/Gauge/SETestKit) (`setk`). Its commands and config keys are in `setk guide`, its own how-to written for agents.
The rest of this section is only the MES side, which works with any such tool. Checked at MES `6eab7a4`:

- **Read MES's state from inside [SOFT: ran in setk].** Make an MES checkout the mod under test, deployed under another folder name so the MES your game loads stays untouched, and put your profiles in an extra mod. Test code compiled into that MES copy can read `BehaviorManager.Behaviors` (each `CoreBehavior`: `IsAIReady()`, `Trigger`, `RemoteControl`).
- **Attach a behavior to a grid the test built [SOFT: ran in setk]:** write `[RivalAI Behavior]`, `[BehaviorName:]` and `[Triggers:]` into the Remote Control's CustomData, then call `BehaviorManager.RegisterBehaviorFromRemoteControl(remote)`.
- **Reset sandbox variables at the start of every scenario [SOFT: ran in setk]:** counters and booleans carried over from one scenario to the next.
- **Damage in a test needs an attacker with an owner [HARD].** MES finds the attacker's owner only from a hand gun, a tool, a block or a grid, never from a character (`DamageHelper.GetAttackOwnerId`, MES `1e10906`). Damage dealt with no attacker, such as setk's `damage` command, never passes `IsAttacker*` or the reputation rules behind it. Fire from a player-owned block instead: setk `fire <block> projectile LargeCaliber` [SOFT: ran in setk].
- **Read `/MES.IGGB` from a separate test mod [HARD]**, no reflection needed:
  1. Get the MES API dictionary (mod message `1521905890`); `"ChatCommand"` is an `Action<string, MatrixD, long, ulong>`: command, camera matrix, identity ID, Steam ID (`API/LocalAPI.cs`).
  2. Register a secure message handler on network ID `42007`. The game allows several per ID, so MES keeps its own.
  3. Call it with `/MES.IGGB` and a camera matrix at the grid's centre: the report covers the first NPC grid the camera line crosses.
  4. The reply is a `SyncContainer` (`int Mode` tag 1, `byte[] Data` tag 2). For Mode 3, `Data` is a `ChatMessage` whose `ClipboardPayload` (`string`, tag 6) is the whole report. Two small ProtoContract classes with those tags read it.
  5. Useful lines: `GPS:Position:x:y:z:`, `GPS:Current Waypoint:x:y:z:` and `Offset Waypoint:` (parse with `Vector3D.TryParse`).

  Each call also overwrites the clipboard and shows a notice, so poll a few times a second at most.
