# NPC Bots & Crews Reference

Bots on MES encounters: Keen's combat bots (the Warfare 3 bots, SE 1.211) spawned through MES `[MES Bot Spawn]` profiles, Keen's own prefab crews, AiEnabled bots, and the despawn rules that apply to all of them.

> [!IMPORTANT]
> **Version.** MES support for Keen's bots shipped in MES 2.76.00 (Workshop update 2026-11-23; commits from 2026-11-13 on, including the fixes up to `2b1e88b`). On 2.75.03 and older, `[MES Bot Spawn]` spawns AiEnabled bots only (§8) and `[UseAiEnabled:]` defaults to `true`. MES 2.77.01 added bot interactions (§6A) and made `[SpawnSeated:false]` the default; 2.77.02 fixed `[CheckMainCockpitOccupied:]` (§5), and master `25dbcb6` (not released yet) makes its `[MainCockpitOccupied:]` partner default to "seat empty". The tag cache has the tags in §3-§5. MES line numbers are for `master` at `88ebcf0`; game references are SE 1.211.018 (the 2026-11-20 patch; the bot code is the same as in 1.211.017).

---

## 1. Keen's Bots (Game Side)

**[HARD]** From `IMyNPCSpawnerSessionComponent` and `MyBotAnchorComponent.cs`:

- **Squads**: a bot spawned with a grid joins that grid's squad. Squad members share alerts from damage to the grid, hits on any member and gunshots near the grid, and stay leashed to the grid. A bot spawned without a grid reacts only to hits on itself. One squad per grid; all its bots share the first bot's faction.
- **Behavior** is the bot definition's behavior tree. No ModAPI call (so no MES tag) can send a bot somewhere, pick its target or change its behavior. MES can only spawn bots, seat or unseat them, and delete them.
- **Setup** per bot: a weapons container (a `ContainerTypeDefinition` such as `NPCWeaponsContainerType`), a chat message set (`NpcChatMessageSetDefinition`) and loot (the faction's `BotLootContainerType` unless overridden).
- **Keen's own prefab crews**: the prefab or spawn-group prefab fields `MinNPCCount`/`MaxNPCCount`, `NPCBotSubtypes`, `NPCWeaponsContainerType`, `NPCChatMessageSet`, `NPCSpawnBlocksOverride`, `NPCSpawnPointsOverride` and `NPCHealth` create an "encounter crew" when the spawn group spawns. MES raises the same spawn event for its own spawns (`PrefabSpawner.cs:367`, already in 2.75.03), so these fields crew MES encounters too. MES does not link those bots to the grid: `[RemoveBotsFromGrid:]`, `[EjectBotsFromSeats:]` and `[CheckBotsRemaining:]` never see them, and Keen refuses `[AddBotsToGrid:]` on a grid that already has an encounter crew.

---

## 2. What Removes a Bot

| Cause | When | Source |
| :--- | :--- | :--- |
| Keen's distance sweep | Every 120 s: every bot more than 400 m from a human player who controls a character or a ship. Both values are hard-coded, and there is no exception for ModAPI or MES bots. A bot in a cockpit or seat is deleted with the others; one in a cryo chamber keeps its body but loses its player and AI. | `MyEnvironmentBotSpawningSystem.cs:20,26,112`, `MyPlayerCollection.cs:1756` **[HARD]** |
| Keen's encounter crew (§1) | No player within the encounter despawn distance (600 m default): the crew is despawned. | `MyGridBotPopulator.TickAnchor` **[HARD]** |
| MES grid cleanup | MES despawns the grid: its MES bots are deleted first. | `GridCleanup.cs:128` **[HARD]** |
| `[RemoveBotsFromGrid:true]` | The action runs (§5). | `ActionSystem.cs:2137` **[HARD]** |

> [!CAUTION]
> **[HARD] MES crews despawn by distance.** Keen's `SpawnBot` comment ("never despawns by distance") and the MES bot primer say these bots persist away from players. That holds for the squad, which never despawns anything, but the separate wildlife sweep above still deletes them. Modders have seen it in game with bots spawned through the ModAPI; an MES crew has not been tested in game yet. Keen had told the MES maintainer that these bots do not despawn by distance, and as of 2026-11-21 the maintainer is asking Keen whether a game patch will change it.
> - A crew on an encounter with no player within 400 m can be gone within 2 minutes of spawning.
> - MES then drops the deleted bots from the grid, so `[CheckBotsRemaining:]` counts 0 and a "crew wiped out" trigger fires without a fight. Suggestion: pair that trigger with `[Type:PlayerNear]` or a damage trigger, or add the crew from a `PlayerNear` trigger instead of at spawn.

---

## 3. Bot Spawn Profile (`[MES Bot Spawn]`)

```xml
<EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">
  <Id>
    <TypeId>Inventory</TypeId>
    <SubtypeId>ModPrefix-BotSpawn-Guard</SubtypeId>
  </Id>
  <Description>
    [MES Bot Spawn]
    [BotType:HumanoidBot/CombatAstronaut]
    [BotFactionTag:{Faction}]
    [SpawnBlocks:MyObjectBuilder_CryoChamber/LargeBlockCryoChamber]
    [SpawnSeated:true]
    [Tags:Guards]
  </Description>
</EntityComponent>
```

| Tag | Default | Notes **[HARD]** (`BotSpawnProfile.cs`, `BotSpawner.cs`) |
| :--- | :--- | :--- |
| `[UseAiEnabled:]` | `false` (was `true` up to 2.75.03) | `true` takes the AiEnabled path (§8). AiEnabled profiles that relied on the old default need `[UseAiEnabled:true]`. |
| `[BotType:]` | none | Bot definition ID, `HumanoidBot/CombatAstronaut` or with the `MyObjectBuilder_` prefix (both parse). |
| `[BotFactionTag:]` | none | Required: a faction tag that exists in the world, or the action logs `Could not find faction with tag` and spawns nothing. `{Faction}` resolves. Every bot on one grid must share a faction (Keen's squad rule). |
| `[BotDisplayName:]` | random `CharacterName` | |
| `[WeaponsContainerId:]` | the definition's `StartingItem` | `ContainerTypeDefinition` subtype. |
| `[LootContainerId:]` | the faction's loot | `ContainerTypeDefinition` subtype. |
| `[ChatMessageSetId:]` | the definition's set | `NpcChatMessageSetDefinition` subtype. |
| `[SpawnBlocks:]` | none | Block IDs **with the `MyObjectBuilder_` prefix**, e.g. `MyObjectBuilder_Cockpit/LargeBlockCockpitSeat`. MES compares the text with the block's full ID string (`ActionSystem.cs:2074`), so `Cockpit/LargeBlockCockpitSeat` never matches. |
| `[SpawnSeated:]` | `true` up to 2.77.00; `false` from 2.77.01 (`a3a6ae4`) | See §4. Seated crews set `[SpawnSeated:true]` explicitly, or 2.77.01+ stands them up. |
| `[SpawnInMainCockpit:]` | `false` | 2.77.00+: with `[SpawnSeated:true]`, only a free cockpit set as Main Cockpit counts as a seat (`BotSpawner.cs:223`), so one bot per main cockpit. |
| `[Color:]` | unset | Suit RGB, 0-255: `[Color:{X:200 Y:30 Z:30}]`. |
| `[AssetOverrideSets:]` | faction skin | Skin set names from `SkinSetEnum` (`Soldier`, `Hazmat`, `Scavenger`, ...). One name per tag line; repeat the tag for more, and MES picks one at random. A comma list in one tag parses as a combined enum value and gives the wrong skin or none. `FactionDefault` adds nothing. |
| `[Tags:]` | none | Labels for the §5 filters, merged with the action's `[BotTags:]`. |
| `[InteractionCommandId:]`, `[BlockInteractionType:]`, `[InteractionBlockId:]`, `[InteractionBlockName:]` | none, `Contract` | 2.77.01+ (`a3a6ae4`; `Services`, `ATM` types `68b89bf`): a player can use the bot. See §6A. |
| `[InteractionDialogueBank:]`, `[InteractionActiveDialogueCueId:]`, `[InteractionPlayerConditionIds:]` | none | Master `9187e56`, not released yet: the bot speaks a dialogue bank line when used. See §6A. |

---

## 4. Spawning a Crew (`[AddBotsToGrid:true]`)

A RivalAI Action only. Event Actions cannot spawn bots (there is no grid to tie the squad to), and spawn-group bots are AiEnabled only (§7).

```
[AddBotsToGrid:true]
[BotSpawnProfileNames:ModPrefix-BotSpawn-Guard]
[BotCount:3]
[BotTags:Guards]
```

**[HARD]** (`ActionSystem.cs:2047`, `BotSpawner.cs:210-340`):
- **One profile per run**: MES picks one name from `[BotSpawnProfileNames:]` and spawns all `[BotCount:]` bots from it.
- **Placement**: blocks on the grid matching the profile's `[SpawnBlocks:]`, or the action's `[BotSpawnBlockOverrides:]` in their place (`[SpawnBlockOverrides:]`, as the MES bot primer writes it, is not parsed). `[BotSpawnBlockNameOverrides:]` (master `2fb93d0`, not released yet) narrows either list to blocks whose custom name is in it (`FatBlock.DisplayNameText`, `ActionSystem.cs:2072-2085`), so one named cockpit takes the crew. With no matching block, `[BotSpawnPointOverrides:{X:0 Y:1 Z:-2}]` gives positions relative to the Remote Control (comma list or repeated tags). With neither, nothing spawns.
- **`[SpawnSeated:true]`** (the default up to 2.77.00; `false` is the default from 2.77.01, `a3a6ae4`): only working, unoccupied seats count (cockpits, seats, cryo chambers). Other spawn blocks are skipped, so once the seats are full the remaining bots do not spawn (`No valid SpawnBlocks on grid` in the spawn log). Match `[BotCount:]` to the seats. Bots are seated one tick after they spawn. There is no standing fallback by design: a seat fills its block's space, so it has no safe spot for a standing bot (MES maintainer, 2026-11-21). The bot is created at the seat before it sits: up to 2.77.00 at the center of the seat model's bounding sphere, from 2.77.01 (`72fd1ba`) at the seat block's position (`GetPosition`), a change meant to stop bots appearing in the wrong place when they leave the seat (untested).
- **`[SpawnSeated:false]`** (the default from 2.77.01): seats are skipped; each bot appears at the center of a non-seat spawn block, facing the Remote Control's backward direction, with no gravity correction.
- **Keen's refusals** go to the game log as `SpawnBot: '<type>' not spawned; ...`: the grid already has an encounter crew, the squad has living bots of another faction, the bot limit is reached, or the bot type or faction is unknown.
- `[OnlySpawnBotsInPressurizedRooms:]` applies to AiEnabled bots only.

---

## 5. Managing Crews

**[HARD]** (`ActionSystem.cs`, `ConditionProfile.cs`, `NpcData.cs:1209`):
- `[RemoveBotsFromGrid:true]` deletes the grid's MES bots; `[EjectBotsFromSeats:true]` makes the seated ones stand up. With `[BotTags:]`, only bots carrying one of those tags. The same `[BotTags:]` also labels bots that `[AddBotsToGrid:]` spawns, and in one action the add runs first, so keep adding and removing in separate actions.
- `[CheckBotsRemaining:true]` with `[MaxRemainingBots:]` and/or `[MinRemainingBots:]` (either one satisfied passes) counts the grid's MES bots that still exist. **Always set `[CheckBotTags:]`**: the count includes only bots with one of those tags, so without it the count is always 0. `[MaxRemainingBots:0]` is then true at once, and `[MinRemainingBots:1]` is never true. From 2.76.00 an empty `[CheckBotTags:]` counts every MES bot on the grid.
- `[CheckMainCockpitOccupied:true]` (2.77.00+) passes when a cockpit set as Main Cockpit on the grid is occupied (`IsOccupied`: any pilot, player or bot). On 2.77.00 and 2.77.01 it passed with the Main Cockpit empty too; fixed in 2.77.02 (`43bcb4a`). On 2.77.02 `[MainCockpitOccupied:]` is parsed but never read, so the tag can't ask for an empty seat. **On master from `25dbcb6` (not released yet) it is read**: `[MainCockpitOccupied:true]` passes on an occupied Main Cockpit, `false` (the default) on an empty one (`ConditionProfile.cs:2122-2150`), so a profile with `[CheckMainCockpitOccupied:true]` alone flips to "seat empty" on the next release. Write both tags. Either way only the first Main Cockpit MES finds counts, and a grid without one never passes.
- `[IsTargetBot:true]` is true when the current target is a bot. From 2.76.00, `[IsTargetGrid:true]` matches only grids and blocks; it used to match anything that was not a player.
- `[Target:]` in `[RivalAI Target]` gains `Bot`, `PlayerAndBot`, `PlayerAndBotAndGrid` and `PlayerAndBotAndBlock`. A bot target candidate is any bot MES tracks within `[MaxDistance:]`, Keen crews and other mods' bots included (`TargetingSystem.cs:525`).
- WeaponCore homing weapons whose threats include Characters accept a bot target (`CoreWeapon.cs`).
- MES bots are saved with the grid's NPC data (`NpcData.cs:447`) and relinked on load.

---

## 6. Debugging

- `/MES.Info.GetActiveBots` copies every bot MES tracks to the clipboard, grouped by grid: name, faction, profile, tags, alive. Bots MES did not spawn (Keen crews, other mods) are listed under "Tracked Non-MES Bots". From 2.77.01 (`fe58879`) a bot with an interaction (§6A) also lists it under `Interactions:`. **[HARD]** From 2.77.01 (`f4c6be7`) a bot whose grid link is gone prints a bare `- ` heading: `"- " + x ?? "null"` applies `??` to the joined string, which is never null.
- `/MES.Info.GetGridBehavior` and `/MES.Info.GetGridData` list the grid's MES bots under `Bots:`.
- Spawn errors go to the spawn log (`/MES.SpawnDebug.Spawning.true`, copied with `/MES.IGLSD.Spawning`). Action errors (unknown profile, missing faction, no spawn blocks) go to `/MES.BehaviorDebug.Action.true` (`/MES.IGLBD.Action`). Keen's refusals are only in the game log.
- To test the distance sweep, spawn the crew, check `/MES.Info.GetActiveBots`, move more than 400 m away for over 2 minutes, come back and check again. The sweep measures from the character or ship you control, so moving only the spectator camera does not count.

### A. Bot Interactions (MES 2.77.01+, `a3a6ae4`)

**[HARD]** (`Helpers/BotInteractions.cs`, `Watchers/BotInteractionWatcher.cs`, `BotSpawner.cs:287`) A Keen bot spawned by `[AddBotsToGrid:]` can carry interactions from its `[MES Bot Spawn]` profile:

- `[InteractionCommandId:<RivalAI Command profile>]`: the bot's grid sends that command, as a `[SendCommand:]` action would.
- `[BlockInteractionType:Contract|Store|Services|ATM]` (default `Contract`; `Services` and `ATM` from `68b89bf`) + `[InteractionBlockId:MyObjectBuilder_<Type>/<Subtype>]` + `[InteractionBlockName:<custom name>]`: opens that block's contract, store, services or ATM screen, as if the player pressed F on it. MES uses the first block within 50 m of the player on an NPC grid whose ID and name match exactly, and uses its model's use detector named `contract`, `store`, `services` or `ATM` (case-sensitive); a block without that detector shows the red HUD line.
- `[InteractionDialogueBank:<bank file>]` + `[InteractionActiveDialogueCueId:<cue>]`, optionally `[InteractionPlayerConditionIds:]` (master `9187e56`, not released yet): the bot speaks a line from that cue of the dialogue bank (`.xml` is added if missing). The line goes out through the bot's grid with the bot's name as author, to every player within **20 m of the grid's Remote Control** (not of the bot) who meets all the player conditions (none = everyone), checked at the bot's position (`BotInteractions.cs:249-304`). It rewrites the bank's shared chat profile for every grid using that bank (`dialogue_and_chat.md` §2), so give it a bank of its own. A RivalAI action changes the cue: `[ChangeBotInteractionActiveCueId:true]` + `[BotInteractionActiveCueId:<cue>]` + `[BotTags:]` (required: without bot tags no bot changes; `ActionSystem.cs:2164-2186`).
- Each is set up once, at spawn: the block must already be on the bot's grid with that exact name, and the command profile and dialogue bank must exist. Otherwise the bot gets no interaction. From master `9187e56` a missing command profile or bank writes an `Error` behavior log line, and so does every bot spawn that sets neither (it looks up an empty command profile and a bank named `.xml`; `BotSpawner.cs:291-294`).
- In game, looking at the bot within 2.5 m (or at the seat it sits in) highlights it. Use (F), or the primary action with no tool in hand, runs every interaction it has. A failure shows a red HUD line (`Failed to trigger bot ... interaction.`).
- The watcher runs only on a client or a local game host (`IsDedicated` skips it), and so does the command or dialogue it sends. Whether it works for a client of a dedicated server, where RivalAI behaviors run on the server, is not shown in the code: test it there before relying on it. The dialogue path reads `LinkedNpc.Grid.Behavior` with no null check (`BotInteractionWatcher.cs:120`), so a bot whose grid link is gone throws there instead of showing the red line.
- Side effect: while any cockpit-type block is occupied, MES moves its `cockpit` use point out of reach on every machine (`ReplaceUseObjectCockpit`, all `MyObjectBuilder_Cockpit` blocks), so pressing F on an occupied seat does nothing.
- `[CustomFunctionInteraction]` is declared but not parsed, and its `Activate` is a stub.

---

## 7. Known Issues (re-checked on 2.77.00, `c2e5df0`)

- **Spawn-group bots are AiEnabled only.** `[CreatureSpawn:true]` + `[BotProfiles:]` always takes the AiEnabled path whatever `[UseAiEnabled:]` says (`BotSpawner.cs:77`, 2.77.00 `e630fe0`); only the RivalAI action reads that tag. Without the AiEnabled mod nothing spawns, and Keen bots can come only from `[AddBotsToGrid:true]`. On 2.76.00 the path was built-in instead, logged `No SpawnBlocks nor SpawnPoints defined` and spawned nothing. Spawn groups using `[CreatureIds:]` are unaffected.
- **Modded animal bots without a `WildlifeCategory` spawned everywhere** when MES's creature override was on (`OverrideVanillaCreatureSpawns` or the planet creature add-on): MES turns vanilla creature spawns off per category, and Keen no longer gives a missing category a default (**[SOFT]**, PR #489's tests). Fixed in 2.77.01 (`e63d60b`, PR #489): at load (`BotSpawner.BotOverrideConfig`) MES sets each such definition to `Spider` (behavior type `Spider`) or `Wolf` and logs `Detected missing WildlifeCategory in Bot Definition '<subtype>'` to the spawn Error log and the game log.
- **The distance sweep** (§2) deletes MES crews away from players. This is game code, not MES; the MES maintainer is waiting on Keen (2026-11-21).

---

## 8. AiEnabled Bots

With the **AiEnabled** mod loaded, `[UseAiEnabled:true]` profiles spawn AiEnabled bots:

```xml
<Description>
  [MES Bot Spawn]
  [UseAiEnabled:true]
  [BotType:<AiEnabled bot subtype>]
  [BotBehavior:Soldier]
  [BotDisplayName:Security]
  [CanUseSeats:true]
  [CanDamageGrids:false]
</Description>
```

1. **Crew inside a live grid (RivalAI Action)**: `[AddBotsToGrid:true]` + `[BotSpawnProfileNames:]` + `[BotCount:]`, optionally `[OnlySpawnBotsInPressurizedRooms:true]`. AiEnabled picks free spots on the grid itself; `[SpawnBlocks:]` and `[SpawnSeated:]` do not apply.
2. **Standalone ground spawns (Spawn Conditions)**: `[CreatureSpawn:true]` + `[BotProfiles:]` + `[MinCreatureCount:]`/`[MaxCreatureCount:]` + `[MinCreatureDistance:]`/`[MaxCreatureDistance:]`. MES picks one listed profile at random per bot (`BotSpawner.cs:74`); 2.76.00 spawned nothing here (§7).

- AiEnabled bots need navigable corridors or walkable surfaces on the grid.
- Up to 2.75.03 `[UseAiEnabled:]` defaults to `true`; without the AiEnabled mod loaded, only vanilla creature types spawn.
- `[BotBehavior:]` is the AiEnabled role and must be set: the default `Default` is not a role, and AiEnabled refuses the bot. Roles: [`third_party_integrations.md`](third_party_integrations.md) §3.
