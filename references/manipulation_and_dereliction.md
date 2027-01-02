# Grid Manipulation & Dereliction Reference

Comprehensive reference for MES grid manipulation profiles, block replacement systems, weapon randomization, dereliction damage physics, and loot tables. Bot spawning is in [`bots_and_crews.md`](bots_and_crews.md).

---

## 1. Manipulation Profile Architecture (`[MES Manipulation]`)

Manipulation profiles modify NPC grids at the moment of spawning, before physics or AI initialize. Attach them to a spawn group with `[ManipulationProfiles:]` (or `[ManipulationGroups:]`); tags written directly in the `[Modular Encounters SpawnGroup]` Description are also parsed as its first Manipulation profile.

```xml
<EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">
  <Id>
    <TypeId>Inventory</TypeId>
    <SubtypeId>ModPrefix-Manipulation-Standard</SubtypeId>
  </Id>
  <Description>
    [MES Manipulation]
    [UseBlockReplacerProfile:true]
    [BlockReplacerProfileNames:ModPrefix-BlockReplacement-Military]
    [RandomizeWeapons:true]
    [WeaponRandomizerTargetWhitelist:LargeGatlingTurret]
    [UseGridDereliction:true]
    [DerelictionProfiles:ModPrefix-Dereliction-Wreck]
    [ClearGridInventories:true]
  </Description>
</EntityComponent>
```

### Key Manipulation Capabilities:
- **Block Replacer**: `[UseBlockReplacer:true]` + `[ReplaceBlockOld:]`/`[ReplaceBlockNew:]` pairs (or `[ReplaceBlockReference:]`), or `[UseBlockReplacerProfile:true]` + `[BlockReplacerProfileNames:]` pointing at `[MES Block Replacement]` profiles. `[ConvertToHeavyArmor:true]` is a built-in replacement set.
  - **[HARD]** A replacement is skipped unless both blocks have the same `Size`, unless `[RelaxReplacedBlocksSize:true]` (`BlockReplacement.cs:90`). Profiles run in the order listed, so once one profile has replaced a block, a later profile matching the old subtype never sees it.
  - **[HARD] `[IgnoreGlobalBlockReplacer:true]` only works on the first manipulation profile to run.** `ImprovedSpawnGroup` always builds `ManipulationProfiles[0]` from the spawn group's own `<Description>`, then appends `[ManipulationProfiles:]` and `[ManipulationGroups:]` (`ImprovedSpawnGroup.cs:89-90, 129-130, 251-254, 334-337`, MES `21a4b61`). `PrefabManipulation.ProcessPrefab` runs `PrefabData` manipulations first and then the spawn group's list (`PrefabManipulation.cs:65-93`); the first profile that passes conditions checks `IgnoreGlobalBlockReplacer` and sets `AppliedGlobalManipulations = true` (`:390-431`). Put `[IgnoreGlobalBlockReplacer:true]` directly in the `[Modular Encounters SpawnGroup]` `<Description>` (or in the first passing `PrefabData` manipulation); putting it only in a referenced `[MES Manipulation]` profile is silently ignored. `audit_mes_references.ps1` (Pass 4d) warns on this.
- **[HARD] RivalAI block:** with `[UseRivalAi:true]` + `[RivalAiReplaceRemoteControl:true]`, MES turns the grid's main (or first) Remote Control into a RivalAI control module (`BehaviorBuilder.cs:74-90`). Block replacement runs first (`PrefabManipulation.cs:374` before `:518`), so a replacer that turns a cockpit seat or AI block into `RivalAIRemoteControlLarge` also works. A grid with neither gets **no behavior** ("Following Behavior Could Not Be Applied"), silently.
  - `audit_mes_references.ps1` (Pass 4c) warns on a RivalAI `<Behaviour>` without both tags, a prefab with no (named) remote, and a behavior baked into a vanilla remote's CustomData (MES only starts behaviors on RivalAI control modules). Warnings only: vanilla setups are legal.
  - **[HARD] Both tags must be in the same manipulation profile.** Each profile runs `RivalAiInitialize` on its own, and only `[RivalAiReplaceRemoteControl:true]` assigns the remote that receives the behavior; `[UseRivalAi:true]` alone writes it to no remote, not even an existing `RivalAIRemoteControlLarge`. Without a RivalAI behavior set, MES hands the `<Behaviour>` name to Keen's drone AI (`NpcData.cs` `SetDroneBehaviourFull`), which is the right path for a vanilla remote with a Keen drone behavior. `[ManipulationProfiles:MES-Manipulation-RivalAi]` (shipped with MES) sets both.
  - **[HARD] `[ConvertAllRemoteControlBlocks:true]` and vanilla remotes:** from 2.75.03 (`8d5a36d`, PR #442) it matches the vanilla `LargeBlockRemoteControl`/`SmallBlockRemoteControl` subtypes and converts them. Up to 2.75.02 it matched `RemoteControlLarge`/`RemoteControlSmall`, so it never converted vanilla remotes (`BehaviorBuilder.cs:30`).
- **[HARD] Grid locks: the last profile wins.** `[GridsAreEditable:]` and `[GridsAreDestructable:]` both default to `true` (`ManipulationProfile.cs:330-331`), and every profile that passes its chance roll writes both to the grid with no condition (`GeneralManipulations.cs:40-43`), in list order (`PrefabManipulation.cs:81-93`). So a lock set by an earlier profile, or by the spawn group's own Description (the first profile), is undone by any profile listed after it. Put the lock profile last, or repeat the lock in the last profile. A behavior trigger with `[GridEditable:No]` can lock it again after spawn, but the grid is open until that trigger runs.
- **[HARD] Profile gates `[ManipulationMinBlockCount:]`/`[ManipulationMaxBlockCount:]`** (`PrefabManipulation.cs:177-190`, `-1` = off): up to 2.77.00 they compared the spawn's **threat score**, not a block count, so a block-count gate skipped profiles by the area's threat. From 2.77.01 (`7022da2`, PR #491) they compare the prefab's total block count (all its grids), reset for each spawn. `[ManipulationThreatMinimum:]`/`[ManipulationThreatMaximum:]` compare the threat score ([`spawning_and_conditions.md`](spawning_and_conditions.md) §3C).
- **Weapon Randomizer**: `[RandomizeWeapons:true]` (§2).
- **Dereliction**: `[UseGridDereliction:true]` + `[DerelictionProfiles:]` (§3). Without the gate, `PrefabManipulation.cs:672` skips dereliction entirely.
- **Inventory Control**: `[ClearGridInventories:true]`, ContainerType assignment (§6). Ammo/fuel top-up is a spawn-group feature (§5).
- **Hull Cosmetics**: `[RecolorGrid:true]` + `[ColorReferencePairs:]` (or `[RecolorOld:]`/`[RecolorNew:]`), `[ShiftBlockColorsHue:true]`, `[AssignGridSkin:]`, `[SkinRandomBlocks:true]` + `[SkinRandomBlocksTextures:]` + `[MinPercentageSkinRandomBlocks:]`/`[MaxPercentageSkinRandomBlocks:]`, `[ReskinTarget:]`/`[ReskinTexture:]`.
  - **[HARD] Color matching** (2.75.03+, `9909489`, PR #457): `RecolorOld`/`ReskinTarget` in the manipulation and `OldBlockColors` in the action treat a block as a match when each of its three `ColorMaskHSV` numbers is within 0.001 of the given color, so 3-decimal values and the color menu's one-decimal H/S/V (hue in degrees, the others in percent, converted to the stored 0-1 and -1 to 1 ranges) match. Up to 2.75.02 the manipulation needed every digit equal to the prefab's, and the action rounded both colors to 3 decimals, which still missed values like a stored hue of 0.152777776 typed as 0.152.
  - **[HARD] Hue swap** (2.78.00+; `CosmeticEffects.ReplaceColorsAndSkins`): `[RecolorHuesFrom:]`/`[RecolorHuesTo:]` (comma lists of decimals, paired by index; a `From` with no matching `To` is skipped) set a block's hue to the `To` value when its hue alone is within 0.001 of the `From` value, keeping its saturation and value, so one pair repaints every shade of a color. Manipulation profile only, under `[RecolorGrid:true]`; the RivalAI `RecolorGrid` action has no hue swap. Hue is the stored 0-1 number (degrees / 360, e.g. 30° = 0.0833333), not degrees like `[ShiftBlockColorAmount:]`. Order per block: `RecolorOld`/`RecolorNew` first, then the first matching hue pair, then `ReskinTarget`, each matching the color the step before left, so a reskin target must use the swapped hue. Hue 0 also matches unpainted grey blocks (`ColorMaskHSV` 0,-1,0) and other unsaturated paint; their look does not change.
  - **[HARD] `RecolorGrid` after part of the grid breaks off** (`GridSystem.RecolorBlocks`, 2.75.03+, `4ba8c67`, PR #456): an invalid block is now removed from `AllBlocks`, the list the loop walks. Up to 2.75.02 it was removed from `AllTerminalBlocks`, which could throw or drop the wrong terminal block.
- **Thrust Restrictions**: `[ConfigureSpecialNpcThrusters:true]` with `[RestrictNpcIonThrust:]` / `[RestrictNpcAtmoThrust:]` / `[RestrictNpcHydroThrust:]` and per-type `ThrustForceMultiply` / `ThrustPowerMultiply` tags (e.g. `[NpcAtmoThrustForceMultiply:]`). MES has no thruster-type conversion tag.

---

## 2. Weapon Randomizer & Public Block Constraints

MES includes an automated weapon replacement pipeline that dynamically upgrades or randomizes turret and fixed-weapon arsenals:

- `[RandomizeWeapons:true]`: Master switch.
- `[WeaponRandomizerTargetWhitelist:<SubtypeId or TypeId/SubtypeId>]` / `[WeaponRandomizerTargetBlacklist:...]`: Which weapon blocks on the prefab may be replaced (`WeaponRandomizer.cs:969` matches either form).
- `[WeaponRandomizerWhitelist:...]` / `[WeaponRandomizerBlacklist:...]`: Which weapons may be installed as replacements.
- `[RandomWeaponChance:<int>]`, `[RandomWeaponSizeVariance:<int>]`, `[NonRandomWeaponNames:]` / `[NonRandomWeaponIds:]`.
- **[HARD] What it replaces**: only prefab blocks whose builder is a `MyObjectBuilder_UserControllableGun` (vanilla turrets and fixed guns, `WeaponRandomizer.cs:363`), and only when their exact TypeId/SubtypeId has a definition (322-335). A WeaponCore weapon built on `ConveyorSorter` stays as placed: it can be installed as a replacement but is never replaced, so it needs no `[NonRandomWeaponNames:]` entry.
- **[HARD] No weapon fits**: up to 2.78.00 the old weapon is removed before a replacement is found, so a mount that no allowed weapon fits (size, mass, occupied cells) spawns empty. From master `9a509c6` (not released yet) the old weapon stays.
- **[HARD] Flare launchers**: from master `fc61a74` (not released yet) the four vanilla ones (`LargeFlareLauncher`, `SmallFlareLauncher` and their `Inset` versions) are neither replaced nor picked at random, only by name through `[NonRandomWeaponNames:]`. The match is on the exact SubtypeId, so a modded copy such as `LargeFlareLauncher_NPC` is still randomized.

### The `<Public>true</Public>` Requirement & Block Restrictions:
> [!CAUTION]
> **[HARD] Public Definition Gate**: In `WeaponRandomizer.cs` (lines 182–194), MES iterates block definitions in the game database and checks `if (!definition.Public)`.
> If a block definition has `<Public>false</Public>` in its SBC definition (common when modders try to hide `_NPC` weapon variants from players natively), MES **skips it** unless:
> 1. A `[MES Weapon Mod Rules]` profile specifies `[AllowIfNonPublic:true]`.
> 2. Or the SubtypeId is in `DefaultPublicBlocks`.
> Custom NPC weapons must have `<Public>true</Public>` in their SBC definition or an explicit weapon mod rule.
>
> **Block Restrictions Mod Interaction**: If you use the Block Restrictions mod to restrict `_NPC` weapons to NPCs only, author the weapon blocks with `<Public>true</Public>` in SBC as normal. Block Restrictions dynamically hides them from player G-menus/toolbars on the client and strips them from player grids server-side, leaving `definition.Public` true so MES `WeaponRandomizer` can discover and randomize them without needing weapon mod rule overrides.

---

## 3. Dereliction & Damaged Block Rendering (`[MES Dereliction]`)

Dereliction transforms clean prefabs into battle-damaged, smoking, sparking ruins. Reference it from a Manipulation profile with `[UseGridDereliction:true]` + `[DerelictionProfiles:]`.

```xml
<EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">
  <Id>
    <TypeId>Inventory</TypeId>
    <SubtypeId>ModPrefix-Dereliction-Wreck</SubtypeId>
  </Id>
  <Description>
    [MES Dereliction]
    [Blocks:MyObjectBuilder_CubeBlock/LargeBlockArmorBlock]
    [Blocks:MyObjectBuilder_CubeBlock/LargeBlockArmorSlope]
    [Chance:40]
    [UseSeparatePercentages:true]
    [MinIntegrityPercentage:20]
    [MaxIntegrityPercentage:65]
    [MinBuildPercentage:10]
    [MaxBuildPercentage:45]
  </Description>
</EntityComponent>
```

- **[HARD] `[Blocks:]` is required**: `DerelictionProfile.ProcessBlock()` (line 144) returns immediately for any block not in the `[Blocks:]` list. With `[MatchOnlyTypeId:true]`, a listed block's TypeId matches every subtype of that type. A profile without `[Blocks:]` does nothing.
- `[Chance:<0-100>]`: Per-block roll (default `100`).

### The Separate Percentages Rule:
> [!CAUTION]
> **[HARD] The Scaffolding Trap**: In `DerelictionProfile.cs` (lines 171–188), if `[UseSeparatePercentages:true]` is omitted (it defaults to `false`), MES rolls one value from `[MinPercentage:]`/`[MaxPercentage:]` and sets:
> `build = value; integrity = value;`
> In the Space Engineers engine, when `BuildPercentage == IntegrityPercentage`, a block renders as an **unfinished construction skeleton** rather than a damaged/smoking block!
> Furthermore, `MinIntegrityPercentage`, `MaxIntegrityPercentage`, `MinBuildPercentage`, and `MaxBuildPercentage` are completely ignored unless `[UseSeparatePercentages:true]` is explicitly declared.

### Power blocks that spawn dead
**[HARD]** A block stops working once its integrity is at or below its critical share, which its `<Components>` and `<CriticalComponent>` set (`MyCubeBlockDefinition.cs:642-671`, `MyComponentStack.cs:137`). Vanilla values, worked out from the block definitions:

| Block | Stops working at |
| :--- | :--- |
| Battery, large grid / small grid / small-grid Small Battery | 49 % / 41 % / 59 % |
| Small Reactor, both grid sizes | 75-76 % |
| Large Reactor, small grid / large grid | 77 % / 86 % |
| Hydrogen Engine, small grid / large grid | 73 % / 83 % |
| Remote Control | 84-85 % |

- Integrity rolled at 40-70 % kills every reactor it hits and some batteries. A lower build value counts too: MES cuts integrity down to it (`DerelictionProfile.cs:184-188`).
- **With no power, or a dead Remote Control, the NPC's behavior never runs**: no trigger fires and no despawn timer counts, a zone's force-despawn included (`IsAIReady`, `CoreBehavior.cs:318-320`; `BehaviorManager.cs:551-577`). With `[IgnoreCleanupRules:true]` on the spawn group MES cleanup skips the grid too (`Cleaning.cs:257`), so it stays.
- A separate dereliction profile for power blocks, with both minimums above these values, leaves them damaged but working.

### Prefab blocks saved under the wrong TypeId
> [!WARNING]
> **[HARD] Manipulation sees the prefab's TypeId; the spawned grid gets the defined one.** A prefab block whose TypeId/SubtypeId pair has no definition (typically a weapon mod that moved a turret from `LargeMissileTurret` to `ConveyorSorter` for WeaponCore, while old prefabs keep the old type) passes through every MES manipulation unchanged: the weapon randomizer skips it, and a dereliction or replacer profile listing the defined type never matches it. Then, as the grid is built, the game's `MyCubeGrid.UpgradeCubeBlock` → `FindDefinitionUpgrade` swaps in the definition with the same subtype through `MyObjectBuilder_CubeBlock.Upgrade`, which keeps integrity, build, owner, position and color but drops every terminal field: `CustomName`, enabled state and settings.
>
> Symptoms: a weapon that spawns at full health although a dereliction profile lists it, a block missing its prefab name (behavior conditions that watch the name never find it, and an on/off state set by `[DisableBlocksWithName:]` resets to the default), and a weapon the randomizer never changes. Fix the prefab: set the block's `xsi:type` to the defined type (`MyObjectBuilder_ConveyorSorter`). Elements that only the old type has are ignored on load.

---

## 4. Bot Spawning (`[MES Bot Spawn]`)

Moved to [`bots_and_crews.md`](bots_and_crews.md): Keen's combat bots, Keen prefab crews, AiEnabled bots, and the rules that despawn bots.

---

## 5. Replenishment (`[ReplenishSystems:]` + `[MES Replenishment]`)

Replenishment is a **spawn-group** feature: with `[ReplenishSystems:true]` in the `[Modular Encounters SpawnGroup]` Description, MES fills ammo, fuel and similar system inventories when the grid spawns (`NpcData.cs:762` → `InventoryHelper.ReplenishGridSystems`). `[ReplenishProfiles:]` (also on the spawn group) points at `[MES Replenishment]` profiles that cap or exclude items:

```xml
<EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">
  <Id>
    <TypeId>Inventory</TypeId>
    <SubtypeId>ModPrefix-Replenish-Ammunition</SubtypeId>
  </Id>
  <Description>
    [MES Replenishment]
    [MaxItemId:MyObjectBuilder_AmmoMagazine/NATO_25x184mm]
    [MaxItemAmount:100]
    [RestrictedItems:MyObjectBuilder_AmmoMagazine/LargeRailgunAmmo]
  </Description>
</EntityComponent>
```

- `[MaxItemId:]` / `[MaxItemAmount:]` are paired lists (index-matched; extra entries are dropped).
- `[IgnoreGlobalReplenishProfiles:true]` on the spawn group skips server-wide profiles.
- **[HARD] Gas tanks (MES 2.75.00, commit `c6ced3e`)**: the `InfiniteTank` block logic refills an NPC-owned hydrogen/oxygen tank to 100% whenever it falls to 25% (checked every 100 ticks). Through 2.74.05 it ran only on cargo-ship grids. Now it runs on any linked grid with NpcData whose `ReplenishSystems` attribute is set, and switches itself off for grids without it. The attribute comes from `[ReplenishSystems:true]` on the spawn group and is also forced on by spawn-time weapon randomization (`PrefabManipulation.cs`). **Fails as**: an encounter with `[ReplenishSystems:false]` and no randomizer now runs its tanks dry, where a cargo ship on 2.74.05 never did. Intended: the 2.75.00 patch notes say tank replenishment now requires `[ReplenishSystems:true]` in the SpawnGroup, so set it on every encounter that must not run out of H2.
- Runtime top-up during combat is a different mechanism: `[UseAmmoReplenish:true]` + `[AmmoReplenishClipAmount:]` + `[MaxAmmoReplenishments:]` in `[RivalAI Weapons]`.

---

## 6. ContainerTypes, Loot Tables & Inventory Injections

ContainerTypes bridge vanilla Space Engineers inventory generation with MES spawning and RivalAI runtime actions.

### A. Vanilla Foundation (`ContainerTypes.sbc`)
In Space Engineers, loot tables are defined in `<TypeId>ContainerTypeDefinition</TypeId>` inside `ContainerTypes.sbc`:

```xml
<Definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema">
  <ContainerTypes>
    <ContainerType CountMin="3" CountMax="4">
      <Id>
        <TypeId>ContainerTypeDefinition</TypeId>
        <SubtypeId>PersonalContainerSmall</SubtypeId>
      </Id>
      <Items>
        <Item AmountMin="1" AmountMax="5">
          <Frequency>1.0</Frequency>
          <Id>
            <TypeId>Ingot</TypeId>
            <SubtypeId>Uranium</SubtypeId>
          </Id>
        </Item>
        <Item AmountMin="1" AmountMax="10">
          <Frequency>1.0</Frequency>
          <Id>
            <TypeId>Ingot</TypeId>
            <SubtypeId>GVK_CUs</SubtypeId>
          </Id>
        </Item>
        <Item AmountMin="1" AmountMax="2">
          <Frequency>0.2</Frequency>
          <Id>
            <TypeId>Component</TypeId>
            <SubtypeId>GVK_TurboEncabulator</SubtypeId>
          </Id>
        </Item>
      </Items>
    </ContainerType>
  </ContainerTypes>
</Definitions>
```

- **`CountMin` / `CountMax`**: Governs how many distinct item types from `<Items>` are rolled for the inventory.
- **`<Frequency>`**: Relative probability weight for an item to be selected.
- **`<AmountMin>` / `<AmountMax>`**: Quantity rolled once an item is selected.
- **GVK Production Pattern**: Overriding vanilla subtypes like `PersonalContainerSmall` (used across Keen prefabs and drop pods) allows injecting server progression items (e.g. Uranium, CUs, RUs, Tech components) globally without editing dozens of prefab blueprints.

### B. MES Spawning Manipulation (`[MES Manipulation]`)
Manipulation profiles modify prefab inventories at spawn:

```xml
<EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">
  <Id>
    <TypeId>Inventory</TypeId>
    <SubtypeId>ModPrefix-Manipulation-LootSetup</SubtypeId>
  </Id>
  <Description>
    [MES Manipulation]
    [ClearExistingContainerTypes:true]
    [AssignContainerTypesToAllCargo:PersonalContainerSmall]
    [UseContainerTypeAssignment:true]
    [ContainerTypeAssignBlockName:Cargo-Valuable]
    [ContainerTypeAssignSubtypeId:HighTierMilitaryLoot]
  </Description>
</EntityComponent>
```

- **`[AssignContainerTypesToAllCargo:<ContainerTypeId>]`**: Replaces the container type on all cargo blocks across the grid (randomly selects if multiple are listed). Automatically ignores decorative DLC lockers.
- **`[UseContainerTypeAssignment:true]`**: **Master Gate** for selective assignment.
- **`[ContainerTypeAssignBlockName:<TerminalName>]`** + **`[ContainerTypeAssignSubtypeId:<ContainerTypeId>]`**: Paired lists mapping block names to specific loot tables.
- **`[ContainerTypeAssignmentReference:BlockName|ContainerTypeId,BlockName2|ContainerTypeId2]`**: Dictionary syntax alternative (`TagParse.TagStringDictionaryCheck`: comma-separated `key|value` pairs). **[HARD]** Every entry needs a `|` (a bare name throws `IndexOutOfRangeException`), and the duplicate check tests the *value* instead of the key, so listing the same block name twice throws on `Dictionary.Add`.
- **`[ClearExistingContainerTypes:true]`**: Flushes pre-existing container types before applying new ones.

> [!CAUTION]
> **[HARD] Silent Failure on List Count Mismatch**: In `ManipulationProfile.cs:1566`, MES checks `this.ContainerTypeAssignBlockName.Count == this.ContainerTypeAssignSubtypeId.Count`. If the counts differ, MES **silently drops all assignments** without error or warning.

### C. Non-Cargo Block Support (`MesContainerTypeKey`)
> [!NOTE]
> **Vanilla Limitation Solved**: In vanilla SE, only `IMyCargoContainer` blocks support `ContainerType`. Cockpits, lockers, cryo pods, and assemblers ignore it.
> **MES Engine Solution**: MES uses internal mod storage (`StorageTools.MesContainerTypeKey`) to assign container types to *any* block with an inventory. During spawn (`InventoryHelper.ApplyContainerTypes()`), MES generates content for all non-cargo blocks carrying this storage key.

### D. MES Loot Profiles (`[MES Loot]`)
```xml
<EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">
  <Id>
    <TypeId>Inventory</TypeId>
    <SubtypeId>ModPrefix-Loot-WreckSupplies</SubtypeId>
  </Id>
  <Description>
    [MES Loot]
    [ContainerTypes:PersonalContainerSmall]
    [ContainerBlockTypes:MyObjectBuilder_CargoContainer/SmallBlockSmallContainer]
    [MinBlocks:1]
    [MaxBlocks:3]
    [AppendNameToBlock:true]
    [AppendedName: [Loot]]
  </Description>
</EntityComponent>
```

- `[ContainerTypes:<SubtypeId>]`: Assigns loot tables to matching container blocks.
- MES's own weapon rack profile is `Loot-WeaponRacks` up to 2.78.00; master `7c82ed5` (not released yet) also accepts `MES-Loot-WeaponRacks`.
- `[MinBlocks:<int>]` / `[MaxBlocks:<int>]`: Limits the number of containers receiving loot.
- `[AppendNameToBlock:true]` + `[AppendedName:<string>]`: Appends a suffix to the block custom name for HUD/terminal visibility. Works only on blocks named in the prefab (below).
- **[HARD] A datapad is lost when the picked block has no saved inventory.** `[AddDatapads:true]` picks random blocks from `[ContainerBlockTypes:]` and adds the pad only to an inventory already saved in the prefab's block (`PrefabInventory.cs:204-228`). Without one nothing is added, yet the log says "Adding Datapad To Block Inventory" and the pad counts towards `[DatapadCount:]`. Cargo containers that a block replacer makes out of blocks without an inventory (conveyors, armor) have none but still get picked. Either list only block types that carry an inventory in the prefab (beds, cockpits), or put the loot in its own manipulation profile, listed on the spawn group before the one with the replacer: profiles run in the listed order, and inside one profile the replacer runs before the loot (`PrefabManipulation.cs:81-93`, `:359`, `:650`). `[ClearGridInventories:true]` in a later profile empties the pads again, so move it into that first one.

> [!WARNING]
> **[HARD] The name suffix needs a named block.** MES adds `[AppendedName:]` only when the prefab saves a `<CustomName>` for the block and that name lacks the suffix (`PrefabInventory.cs:134-136`). A block nobody renamed has no saved name, so it gets its loot and no suffix. Name each loot container in the prefab. `[MatchBlocksContainingName:]` skips unnamed blocks too (`:56`, `:78`).

### E. Runtime Dynamic Loot Swapping (`[RivalAI Action]`)
RivalAI can dynamically swap container loot tables via triggers during combat or encounter progression:

```xml
<EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">
  <Id>
    <TypeId>Inventory</TypeId>
    <SubtypeId>ModPrefix-Action-UnlockVaultLoot</SubtypeId>
  </Id>
  <Description>
    [MES AI Action]
    [ApplyContainerTypeToInventoryBlock:true]
    [ContainerTypeBlockNames:Vault-Safe]
    [ContainerTypeSubtypeIds:HighTierTechLoot]
  </Description>
</EntityComponent>
```

- **`[ApplyContainerTypeToInventoryBlock:true]`**: **Master Gate** for runtime container type changes.
- **`[ContainerTypeBlockNames:<TerminalName>]`** + **`[ContainerTypeSubtypeIds:<ContainerTypeId>]`**: Paired lists targeting inventory blocks when triggers execute.

