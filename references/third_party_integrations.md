# Third-Party Mod & Framework Integrations

Engineering guidelines for integrating Modular Encounters Systems (MES) with major third-party frameworks: CoreSystems (WeaponCore), Defense Shields, AiEnabled, Water Mod, and Torch server plugins.

---

## 1. CoreSystems / WeaponCore (WC) Integration

MES contains built-in hooks for WeaponCore grids, but deep architectural mismatches require strict engineering workarounds:

> WeaponCore itself (CoreParts definition fields, targeting, point defence, turret parts, damage, the API) is covered by the [se-dev-weaponcore](https://github.com/GV-Server-Mods/se-dev-weaponcore) skill and its `audit_coreparts.py`. This section keeps only how MES drives WeaponCore weapons.

### A. The 800m Turret Range Clamp
- **[HARD] Default Clamp**: On grid spawn and weapon randomization, MES executes `SetAutomatedWeaponRanges(useMax: false)` (`GridEntity.cs:1736`), clamping all automated weapon ranges to **800m**.
- **The Fix**: Any combat encounter with long-range or capital weapons must execute `[SetWeaponsToMaxRange:true]` in an early trigger action (e.g. on spawn, on player proximity, or on damage) to allow WC turrets to engage past 800m.

### B. SetWeaponsToMaxRange Bugs: 0 m Weapons and Skipped Subgrid Turrets (MES #332)
Checked against MES upstream master `20d6092` and WeaponCore workshop `3154371364` (`Api/ApiBackend.cs`).

- **[HARD] The Bug (MES issue #332; fixed in MES 2.77.00, PR #475)**: `SetWeaponsToMaxRange` / `SetWeaponsToMinRange` can set every WeaponCore weapon of one block type to **0 m** until the server restarts. Most likely on blocks a weapon randomizer or block replacer has just swapped in.
  - `SetWeaponCoreRandomRanges` reads `GetMaxWeaponRange(block, 0)` once per block **type** and keeps it in the static `DefaultRangeWC` (`WeaponRandomizer.cs:50, 1319-1322`); every later weapon of that type reuses it.
  - WeaponCore's `GetMaxWeaponRange` returns `0` until the weapon's platform is `Ready` (`ApiBackend.cs:1177-1183`). An early first read stores 0 for that type.
  - When ready it returns the weapon's current `MaxTargetDistance`, not the definition's max, so a weapon already clamped to 800 m reports 800.
- **[HARD] More range bugs in the same code**:
  - `SetWeaponCoreRandomRanges` loops over `grid.LinkedGrids` and collects the whole grid's weapons each pass (`GetBlocksOfType` already walks linked grids), so each weapon is set once per subgrid. A closed subgrid `return`s out of the loop early (`WeaponRandomizer.cs:1298-1303`).
  - `SetAutomatedWeaponRanges` loops over the linked grids but reads `this.Turrets` each time (`GridEntity.cs:1736`), so **vanilla turrets on subgrids never get a range set**: neither the 800 m clamp nor `SetWeaponsToMaxRange` reaches them.
- **[HARD] WeaponCore caps the requested range itself**: `SetBlockTrackingRange` sets the smaller of the request and `min(hardpoint MaxTargetDistance, ammo MaxTrajectory)` (`ApiBackend.cs:1258-1279`). It does nothing while the platform is not `Ready` or a weapon has no active ammo, so an early call is skipped, not stored.
- **[HARD] A weapon that is not functional reads range 100 and maximum 0, and comes up at full range once welded** (WeaponCore `6e01748`). WeaponCore does not set up a partly built or broken weapon until the block is functional (`Delay` state, `PlatformInit.cs:84-87`; checked again every 2 s, `SessionCompMgr.cs:170-190`), so it skips both the 800 m clamp and `SetWeaponsToMaxRange`. It then starts at its full range, unless a range is already saved on the block (`WeaponComp.cs:282-283`). A maximum of 0 on a broken weapon is not the bug above.
- **[HARD] After a world load MES does not set max range again** (master `6eab7a4`): `SetWeaponsToMaxRange` marks the grid, and `NpcData.cs:830` skips marked grids. The range survives because WeaponCore saves it. A weapon-randomized grid that never got max range or player damage is clamped to 800 m again on each load.
- **The fix** (PR #475, MES 2.77.00): `DefaultRangeWC` is gone and 800 or `float.MaxValue` goes straight to `SetBlockTrackingRange`; WeaponCore blocks are collected once per grid from each linked grid's `AllTerminalBlocks`; `SetAutomatedWeaponRanges` reads `grid.Turrets` per linked grid. From 2.77.00 a weapon reached before WeaponCore is ready keeps its default range instead of 0 m.
- Dynamically replaced blocks also lose any WeaponCore terminal settings saved in the original prefab blueprint.
- **Production Rule** (on MES builds before 2.77.00): **do not dynamically replace primary WeaponCore weapons**. Bake the exact WeaponCore blocks into the prefab with their ranges, targeting modes and fire rates set. Put long-range vanilla turrets on the main grid, not a subgrid.

### C. Getting MES to Fire WC Fixed Weapons (Prefab Setup & Proxying)
- **[HARD] Why MES-driven fixed guns never fire: the default shoot mode ignores MES.** MES calls `ToggleWeaponFire` (`CoreWeapon.cs:443`), which WeaponCore turns into `RequestShootSync(0, On, Signals.On)` (CoreSystems `ApiBackend.cs:1151`). WeaponCore only acts on that "On" trigger when the weapon's shoot mode is not `AiShoot` (or the signal is `Manual`): `onConfirmed = Trigger == On && (ShootMode != AiShoot || Signal == Manual)` (`SessionUpdate.cs:576`). `AiShoot` (terminal: "Auto (AI Controlled)") is the default (`ProtoWeapon.cs:616`), and a fixed gun (`TrackTargets:false`, `TurretAttached:false`) cannot fire itself in it, so the command is dropped. Setting the block to **Mouse Control** makes MES-driven fixed guns fire (confirmed in game); `KeyToggle`/`KeyFire` also pass the code check but are untested. MES and the WC API cannot set the mode, so either save it in the prefab (protobuf in the block's `ModStorageComponent`) or have a mod set it at spawn through WeaponCore's terminal property `WC_Shoot Mode` (`se-dev-weaponcore` `references/quirks/terminal-api-history.md`). `scripts/wc_shootmode.py` lists and sets it. `classify` sorts each weapon into TURRET (leave on Auto), FIXED-TRACKING (on Auto it fires itself only at projectiles, and only with `Smart` ammo, §G row D; MES fires it on Mouse Control), FIXED (never fires on Auto) or FLARE (§F). `audit --mods <weapon defs>` lints prefabs: it warns on every FIXED gun left on Auto and every FLARE taken off Auto. Use `--exclude` for prefabs MES never fires, e.g. static Wrecks. If the Timer Block proxy below was built because MES's own firing never worked, this may have been the reason. Details: `aircraft_behaviors_and_tuning.md` section 3B.
- **Prefab Pre-Configuration**: Fixed forward-firing weapons must have their WeaponCore settings properly configured before saving the blueprint:
  - **The shoot mode must NOT be "Auto (AI Controlled)"** (see the first bullet below). Set it to **Mouse Control** and save the prefab/blueprint.
  - Correct weapon ID/submunition slot verified.
- **[SOFT] Wide Aiming Tolerance**: Relaxing `[WeaponMaxAngleFromTarget]` from the default narrow value to **8°–12°** significantly helps MES fire fixed guns reliably. Gyro overshoot causes constant near-miss alignment failures at tight tolerances. This applies to **both WC and vanilla fixed weapons**. Confirmed on live server (GVK): wide tolerance is one of the effective workarounds even when Mouse Control mode is correctly set. See §1E for the full `[RivalAI Weapons]` template.
- **The Alignment Flicker Trap**:
  - In `CoreWeapon.cs:443`, MES calls `APIs.WeaponCore.ToggleWeaponFire(true)` when aligned to target and immediately calls `ToggleWeaponFire(false)` if the grid alignment deviates by even a fraction of a degree (`WeaponMaxAngleFromTarget`).
  - Due to gyro overshoot and rotational damping, alignment flickers every tick. For beam weapons, burst cannons, or charge-up railguns, this causes constant stuttering and aborted firing cycles where weapons never complete a shot.
- **[LEGACY] Timer Block Proxy** (no longer needed): Before the AiShoot root cause was identified, a common workaround was triggering a Timer Block that executed WC's own "Shoot Once" terminal action — bypassing the `ToggleWeaponFire` API entirely. This worked because WC honors its own terminal actions regardless of shoot mode. With Mouse Control now the correct fix, the proxy is obsolete for new builds. Existing prefabs that use it can be left as-is.


### D. The Target Lead Prediction Disaster
- **[HARD] MES ignores WeaponCore's `AimLeadingPrediction`.** MES leads targets itself (`UseProjectileLeadPrediction` / `UseCollisionLeadPrediction` autopilot tags, `AutoPilotSystem.cs:1275-1290`); the WC weapon-definition field only affects WC's own aiming (turrets), so changing it does nothing for a fixed gun MES is flying.
- **Why MES Misses 100% of Fixed Shots**:
  - In `AutoPilotSystem.cs:1304`, MES computes target lead using `VectorHelper.TrajectoryEstimation()`, which assumes a simple linear projectile speed, constant acceleration, and zero drag.
  - WeaponCore ammos feature complex ballistic physics: drag curves, acceleration profiles, gravity multipliers, multi-stage velocities, and submunitions that MES's solver cannot model.
  - SE gyroscope rotational inertia causes the NPC ship to constantly hunt and overshoot `_calculatedWeaponPredictionWaypoint`. Against an evasive or maneuvering player ship, fixed weapons spray wildly into empty space.

### E. The NPC Weapon Handicap Architecture
To bring NPC fixed-weapon accuracy on par with player grids, use these proven modding patterns:

1. **Smart / Guided Ammunition**:
   - Equip NPC-only weapons with WeaponCore smart ammunition (`Guidance: Smart` or `Guided`, tracking cones, proximity detonation / flak burst).
   - The NPC only needs to aim within the forward hemisphere; the ammunition closes the lead gap and tracks maneuvering player grids.

2. **Low-Arc Gimbaled Mounts (Disguised as Fixed)**:
   - Configure the weapon in WeaponCore with a small gimbal arc (e.g. 5°–15° traverse/elevation).
   - Lets **WeaponCore's native 60 FPS predictive solver** aim the barrel directly at the target, completely bypassing MES's clumsy hull-turning autopilot.

3. **High-Velocity / Near-Hitscan Projectiles**:
   - Drastically boosting muzzle velocity (e.g. 2,500–4,000 m/s or energy beams) collapses time-to-target (\(t = d / v\)), making lead calculation errors negligible.

4. **NPC-Only Weapon Protection (`<Public>false</Public>`)**:
   - Set `<Public>false</Public>` in the weapon's SBC definition to prevent players from grinding and salvaging these aim-assisted/homing weapons.
   - Pair with `[MES Weapon Mod Rules]` (`[AllowIfNonPublic:true]`) so MES does not skip them during spawning:
     ```xml
     <EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">
       <Id>
         <TypeId>Inventory</TypeId>
         <SubtypeId>ModPrefix-WeaponRules-NpcGuns</SubtypeId>
       </Id>
       <Description>
         [MES Weapon Mod Rules]
         [WeaponBlock:MyObjectBuilder_SmallMissileLauncher/NPC_GuidedRocketPod]
         [AllowIfNonPublic:true]
       </Description>
     </EntityComponent>
     ```

5. **`[RivalAI Weapons]` Profile Tuning**:
   - In `[RivalAI Weapons]`, relax `[WeaponMaxAngleFromTarget]` (e.g. from 2° to 8°–12°) so the NPC doesn't withhold fire forever while gyro-hunting:
     ```xml
     <EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">
       <Id>
         <TypeId>Inventory</TypeId>
         <SubtypeId>ModPrefix-Weapons-NpcCombat</SubtypeId>
       </Id>
       <Description>
         [RivalAI Weapons]
         [UseStaticGuns:true]
         [UseTurrets:true]
         [WeaponMaxAngleFromTarget:10]
         [WeaponMaxBaseDistanceTarget:3000]
       </Description>
     </EntityComponent>
     ```

### F. Flares (Anti-Smart Ammo) on NPCs
Checked against MES `13bcb1d` and WeaponCore workshop `3154371364` (`Data/Scripts/CoreSystems`).

**Bug status (both open as of 2026-10-04):** the MES flare-detection bug is tracked in https://github.com/GV-Server-Mods/GVK-Settings/issues/695, and the WeaponCore `LockedSmartOnly` bug in https://github.com/GV-Server-Mods/GVK-Settings/issues/696. Before relying on either bullet below, ask the user whether it has been fixed, or open the issue yourself if the user has given you permission to.

- **[HARD] MES flare logic only fires on a missile lock.** `CoreWeapon.cs:155-172` marks flare ammo `ReadyToFire` only when the weapon system has `[UseAntiSmartWeapons:true]` (default `false`) **and** `WeaponSystem.CheckForIncomingHomingProjectiles()` gets `true` from `APIs.WeaponCore.GetProjectilesLockedOn(RemoteControl)` (`WeaponSystem.cs:428`). Every other weapon goes through the normal readiness checks (§G).
- **[HARD] MES can't detect WeaponCore 2 flare ammo.** `CoreWeapon.cs:295` sets `_flareAmmo` only from the WC1 field `ammoDef.AreaEffect.AreaEffect == AreaEffectType.AntiSmart`. WC2 ammo defines anti-smart as `Ewar { Enable = true, Type = AntiSmartv2 }`. MES never reads `Ewar` for this, and its `EwarDef.EwarType` mirror in `API/CoreSystemsApiDefs.cs` stops at `Tractor`, without `AntiSmartv2`. So a WC2 flare launcher is handled as an ordinary fixed gun: `[UseAntiSmartWeapons]` does nothing for it, and §C's shoot-mode rules apply.
- **[HARD] WeaponCore bug: `LockedSmartOnly` is inverted.** It's documented as "only fire at smart projectiles locked on to parent grid". But `AcquireProjectile` (`Ai/AiTargeting.cs:684`) **skips** a smart projectile when its target block is on the weapon's own construct (`cube = lp.Info.Target.TargetObject`, then `IsSameConstructAs(...)` → `continue`). With it on, point defense and flares ignore exactly the missiles locked on their own grid. Leave it `false` until WeaponCore fixes it.
- **[SOFT] WC-native fix: let the flare launcher pick its own missiles (confirmed in game on GVK).** Give the NPC flare block its own weapon definition. No turret subparts or Phantom are needed:
  - **AI:** fixed self-tracking, i.e. `TrackTargets = true`, `TurretAttached = false`, `TurretController = false`, azimuth/elevation parts `None`.
  - **Ammo: `Guidance = Smart`, with `Smarts { NoSteering = true, KeepAliveAfterTargetLoss = true, IgnoreAntiSmarts = true }`.** On Auto, WeaponCore fires a fixed weapon by itself only when its target is a projectile **and its own ammo is Smart or Drone**, within `AimingTolerance` (`AiShooting`, `SessionUpdate.cs:818-825`). A `Guidance = None` flare never launches by itself; GVK confirmed this in game. `NoSteering` keeps the Smart flare flying straight. Give NPCs their own copy of the flare ammo so player flares don't change.
  - **Targeting:** `Threats = { Projectiles }`, `IgnoreDumbProjectiles = true` (smart projectiles only), `LockedSmartOnly = false` (see the bug above), and a short `MaxTargetDistance` (about the flare field radius) so it only answers missiles close to its own grid.
  - **UI:** `DisableSupportingPD = true`. The weapon then only targets projectiles locked on its own grid (`ProjectileLockedCache`, `AiSupport.cs:255-280`; forced off on load, `ProtoWeapon.cs:44`). This is the working replacement for `LockedSmartOnly`.
  - **HardPoint:** `AimingTolerance = 180`, so it fires whatever direction the missile comes from (the alignment check is a dot product against this cone, `WeaponTracking.cs:296`). `FireFull = false` stops a burst once the missile is gone; add `ShotsInBurst` / `DelayAfterBurst` only if one missile empties the magazine.
  - **Unique `PartName`** for the NPC copy (row G note below), or MES restocks it with the player definition's ammo.
  - **Prefab:** leave the block on **Auto (AI Controlled)** (`wc_shootmode.py audit` warns if a FLARE isn't). WeaponCore fires it, and on Auto it ignores MES fire commands (`SessionUpdate.cs:576`), so MES can't spam it.
  - **[HARD] Swapping a block to the NPC subtype keeps its saved WeaponCore settings.** The overrides live in the block's `ModStorageComponent` (key `75bbb4f5-4fb9-4230-beef-bb79c9811501`), and `ResetToFreshLoadState` only ever switches targeting off for a definition that can't use it, never back on (`ProtoWeapon.cs:32-45`). A block saved as a non-tracking player flare keeps `Projectiles = false` and never targets a missile. Delete that storage entry so the block starts from the new definition's defaults.
  - **[HARD] In those saved settings a missing switch can mean "on".** WeaponCore leaves a value out when it equals the field's declared default, and for the target switches 9, 10, 11, 14, 32, 33, 35 and 37 that is true (`ProtoWeapon.cs:597-625`). So a saved 0 turned that target off, and it stays off in old prefabs after the weapon's definition turns it on.
- **[HARD] "INSUFFICIENT POWER!!!" on an MES-spawned WeaponCore block is cosmetic.** MES calls `DisableRequiredPower` on every WC weapon when it restocks ammo (`InventoryHelper.cs:291`), so the block asks for 0 MW; the info panel still compares the actual input against `IdlePower` (`EntityEvents.cs:267`). It only shows for weapons idling above 0.01 MW.
- **[HARD] A fixed weapon with unguided ammo hides its targeting controls.** WeaponCore only shows Target Projectiles, Grids, Meteors, Biologicals and similar on a turret or a weapon with guided ammo (`TerminalHelpers.cs:209-246`). A missing toggle doesn't mean the definition is broken.
- **[SOFT] Legacy-field workaround (untested).** WC2's `AmmoDef` still has the WC1 `AreaEffect` struct (`[ProtoMember(13)] AreaDamageDef AreaEffect`, with `AreaEffectType.AntiSmart`). Setting it on an NPC-only flare ammo next to the `Ewar` block should make MES set `_flareAmmo`. Whether WC2 itself reacts to the legacy field is unverified.

### G. NPC Weapon Setup Matrix (who pulls the trigger)
Code-checked against MES `13bcb1d` and WeaponCore workshop `3154371364`. Three facts decide every case: the weapon **class** (`wc_shootmode.py classify`), how MES reads the **ammo guidance**, and the **shoot mode** saved in the prefab.

| Ammo guidance | MES (`CoreWeapon.cs`) | WeaponCore on a MES "On" command (Mouse Control) |
|---|---|---|
| `None` (dumb) | Normal gun: fires when lined up within `[WeaponMaxAngleFromTarget]`, line of sight clear, in range (`:177`, `BaseWeapon.cs:292`) | Fires; no target needed (`RequiresTarget` false, `AmmoConstants.cs:450`) |
| `Smart` / `TravelTo` | **Homing:** fires once it has a target in range whose type is in the weapon's WC `Threats`. **No cone, no line-of-sight check** (`:85-150`, `:294`) | Fires only if the weapon holds a target (`RequiresTarget`), with **no aim check** (`SkipAimChecks` for Smart on fixed mounts, `AmmoConstants.cs:576`; shoot gate `SessionUpdate.cs:839-841`). The weapon takes **only the grid's focus target** (`AiTargeting.cs:187` in the Workshop build), and MES sets that focus only when the grid's behavior has a target and no focus is set yet (`WeaponSystem.cs:620-640`). A grid with no behavior never launches, even switched on, loaded and on Shoot On |
| `Detect*` | Normal gun | These are **mine** guidances (`IsMine`, `AmmoConstants.cs:436`), not "fly straight, then home" |
| WC1 `AreaEffect AntiSmart` / WC2 `Ewar AntiSmartv2` | Flare / not detected (§F) | See §F |

| # | Situation | Shoot mode | MES weapon profile | Notes |
|---|---|---|---|---|
| A | Turrets (incl. gimbals) | Auto | `[UseTurrets:true]` | `[SetWeaponsToMaxRange:true]` or ranges stay clamped to 800 m (§A) |
| B | Dumb fixed gun on an MES-flown craft | **Mouse Control** | `[UseStaticGuns:true]`, cone **8-12°** | MES does lead and aim (§C/§D). A 180° cone means "fire whenever in range" |
| C | Fixed gun with `Smart` ammo (real homing, or a two-stage aim-assist round) on an MES-flown craft | **Mouse Control** | `[UseStaticGuns:true]`; cap range with `[MaxStaticWeaponRange]` | Neither MES nor WeaponCore checks the angle, so it fires off-angle whenever both have a target. The WC `Threats` list filters what MES fires at: a `Grids`-only list never fires at players on foot. Aim-assist pattern: a `Smart` base round with `SteeringLimit = 0` (no steering), plus a timed fragment (`PointAtTarget`, `PointType = Direct`, `DirectAimCone`, `ParentDies = true`). The fragment spawns aimed at the target with lead prediction, but only if the target is inside the cone (`Projectile.cs:3390-3440`); otherwise the base round flies on straight. Use a tracer-only base round so the two don't look like separate shots |
| D | Fixed self-tracking gun | Mouse Control (Auto only for point defense) | either | Auto: WeaponCore fires it by itself **only at projectiles, and only with `Smart`/Drone ammo**, within its `AimingTolerance`; it never auto-fires at grids or characters, and ignores MES. `AiShooting` (`SessionUpdate.cs:818-825`) needs `TargetLock` for any other target, and that is only set for `TurretController` weapons and slaved turret parts (`:704-719`, `:953-957`, `:1011-1012`). Mouse Control: MES decides, per the ammo table |
| E | Fixed guns on a static grid (Wreck, base) | Auto | either | It can't turn to aim, and Auto never fires a fixed gun at grids or characters (row D), so all fixed guns stay silent. Mouse Control with a wide cone fires blind |
| F | Flares | Auto | `[UseAntiSmartWeapons]` not needed | §F |
| G | Any MES-flown prefab | | | `wc_shootmode.py audit --mods <weapon defs>` warns on FIXED guns left on Auto and FLAREs taken off it; exclude static prefabs |

- **[HARD] Give every NPC copy of a weapon its own `PartName`.** MES finds a block's WeaponCore definition by `HardPoint.PartName` and takes the **first** match across all loaded definitions, for ammo restock (`InventoryHelper.cs:407-412`) and weapon setup (`WeaponSystem.cs:191-196`). If an `_NPC` definition shares its name with the player one, MES restocks the player's ammo list and reads the player's settings. On GVK this filled NPC flare launchers mostly with firework magazines they can't fire, so they ran dry after one load.
- **[HARD] An NPC turret with two ammos stops when the selected one runs out.** MES restocks a turret with one of each listed ammo in turn (`InventoryHelper.cs:288` `WeaponCoreReplenishment`), but WeaponCore stays on the selected ammo unless the definition sets `AllowAnyAmmmo` and `AllowAnyAmmmoDefault` (`se-dev-weaponcore` quirks §6).
- **[HARD] MES's own NPC interior turret is a WeaponCore weapon from the WeaponCore upload of 2026-12-23** (fork `a379304`): WeaponCore now ships a definition for `NpcLargeInteriorTurret`, `PartName` "Npc Interior Turret". In worlds with both mods, treat it like the other WeaponCore turrets here. Without WeaponCore, MES master `7dee181` (not released yet) brings the block in line with the current vanilla turret: range 600 m instead of 800, slower turning, and a 0.08 instead of 0.384 inventory.
- **[HARD] `wc_shootmode.py` known gaps.** It only reads definitions written as `WeaponDefinition Name => new WeaponDefinition { ... }`. A definition built by a helper (`WeaponDefinition X_NPC => MakeNpc(X, "Sub_NPC")`) reports "no WeaponCore definition found" and `audit` skips its blocks; one that copies another and swaps its ammo is classified with the original's ammo. Check those blocks by hand.

### H. Turret Relations (Vanilla and WeaponCore) vs MES Targeting
- **[HARD] Two NPC factions: the faction-to-faction relation decides turret fire.** Vanilla `MyIDModule.GetRelationPlayerPlayer` returns `GetRelationBetweenFactions` when both owners are in NPC factions; WeaponCore uses the same call (`Ai/AiDatabase.cs:105`, `:399`: `MyIDModule.GetRelationPlayerBlock`).
- **[HARD] A faction pair with no relation set counts as Enemies** (`GetRelationPlayerBlock` passes `defaultFactionRelations = Enemies`). Set every pair you want Neutral or Friendly at world build.
- **[HARD] An NPC faction and a player: the player's own relation with the NPC faction decides** (`GetRelationBetweenPlayerAndFactionRelationOnly`). That's the value faction-alignment scripts and reputation actions set.
- **[HARD] WeaponCore's Neutrals override is checked against the faction-to-faction relation** (`Ai/AiTargeting.cs:654`) and only matters for Neutral pairs. A weapon with it on also fires on every grid of a faction that is Neutral to its owner, including structures meant to be left alone. It's stored per block in the prefab: field 1 (`Neutrals`) of the same `ProtoWeaponOverrides` message as the shoot mode (§C); `scripts/wc_shootmode.py neutrals` lists and sets it.
- **MES and turrets follow the same data from 2.75.03** (`67320b7`, PR #461; `49b3380`, PR #463 for fixed-gun line of fire): both read the faction-to-faction relation for two NPC factions (`behaviors_and_autopilot.md` target profiles), so turrets, MES targeting and dumb-ammo fixed guns all agree. **Up to 2.75.02 they differed**, because MES used the target owner's own reputation. **[SOFT] Seen in game then:** turrets on faction A's grids fired on faction B with Neutrals off while MES rated B Neutral to A (A–B faction relation Enemies); turrets on faction B held fire on faction C grids that B's MES profile rated Enemy (B–C faction relation Friends). On those builds, set both the faction-to-faction relations (turrets) and the factions' `StartingReputation` or name-based target profiles (MES) so the two agree.

---

## 2. Defense Shields Integration

MES interfaces with DarkStar's Defense Shields API:

- **[HARD] What MES does with shields** (`NPCShieldManager.cs`, `PrefabManipulation.cs`, `6eab7a4`): it can add an NPC shield to a spawning grid by swapping two armor blocks for a shield controller and emitter, then charges it. The Defense Shields mod must be loaded, the grid must not be static, and the shield provider must be on: `EnableGlobalNPCShieldProvider` in the Grids config or the NPC Shield Provider mod. `[AddDefenseShieldBlocks:true]` in a `[MES Manipulation]` profile does nothing while the provider is off; `[ShieldProviderChance:]` is that tag's chance, and `[IgnoreShieldProviderMod:true]` opts out of the global one. No action or trigger changes a shield afterwards: MES calls the Defense Shields API to find, hit and charge shields, but no call sets modulation, overcharge or lockdown, so an NPC shield runs on Defense Shields' own logic and controller settings.
- **[HARD] MES does not count shield hits as player damage** (up to master `6eab7a4`). Its check of the shield's last attackers loops on `i > _lastAttackers.Count`, so it never runs (`GridDamageWatcher.cs:97`, same loop in `WeaponRandomizedGrids.cs:83`). While players hit only the shield, until a block on the NPC takes player damage:
  - `[ActivateTargetLockAfterPlayerDamage:true]` (`[RivalAI Target]`) keeps the NPC from locking a target;
  - a weapon-randomized grid keeps its weapons at 800 m, unless `SetWeaponsToMaxRange` has run or the `RandomizedWeaponsUseFullRange` setting is on.
- **[HARD] No trigger type reports a shield going down.** `[Type:Damage]` fires on block damage only: a WeaponCore hit the shield absorbs goes to the shield mod's API (`SessionDamageMgr.cs:321`, WeaponCore `6e01748`), never to the game's damage system, so the trigger stays quiet until shots reach the hull. Vanilla weapons against a shield are untested **[SOFT]**.

---

## 3. AiEnabled Integration (Hostile Bot Crews)

The AiEnabled mod adds walking bots that path through grids and over terrain. MES spawns them from `[MES Bot Spawn]` profiles; profile tags, spawn paths and despawn rules: [`bots_and_crews.md`](bots_and_crews.md) §8.

- **Profile**: `[MES Bot Spawn]` with `[UseAiEnabled:true]` (the default up to 2.75.03; `false` from 2.76.00)
- **[HARD] The role** (MES `BotSpawnProfile.cs`, AiEnabled `Bots/BotFactory.cs`, Workshop copy of 2026-05-22): MES sends the profile's `[BotBehavior:]` as the AiEnabled role (`[CreatureIds:]` spawn groups send the conditions tag `[AiEnabledRole:]` instead). AiEnabled's roles:

  | Side | Roles |
  | :--- | :--- |
  | Enemy | `ZOMBIE`, `SOLDIER`, `BRUISER`, `GRINDER`, `GHOST`, `CREATURE` |
  | Neutral (joins the `NOMAD` faction) | `NOMAD`, `ENFORCER`, `PATRON` |
  | Friendly (player-owned helpers only) | `REPAIR`, `SCAVENGER`, `COMBAT`, `CREW` |

  - A bot owned by an NPC takes an enemy or neutral role. The name is matched without case, but it must be one of the names above exactly and appear in the AiEnabled config's `AllowedBotRoles`; any other name makes AiEnabled refuse the bot and log `Something attempted to spawn a <role> helper which is not in AllowedBotRoles.`
  - **MES's default `[BotBehavior:Default]` is not a role, so the bot is refused.** Always set it, e.g. `[BotBehavior:Soldier]`. Read in code, not tested in game.
  - A blank role (the `[AiEnabledRole:]` default) picks one from the bot subtype: `Space_Skeleton` Grinder, `Space_Zombie` Zombie, `Boss_Bot` Bruiser, `Ghost_Bot` Ghost, anything else Soldier.

---

## 4. Water Mod & Hydrodynamic AI

When operating on worlds running the Water Mod:

- **Which behaviors stay on water [HARD]**: `Nautical`, `HorseNautical` and `NauticalRoutes` always use water pathing (below); `Patrol` and `Escort` use it only with `[UseWaterPatrolMode:true]` in `[RivalAI Autopilot]` (`Patrol.cs:16`, `Escort.cs:23`); `CargoShip` and waypoint profiles never do. `Nautical` holds position with no target (`Nautical.cs:59-67`) and `HorseNautical` starts no movement until it has one (`HorseNautical.cs:94-98`), so a boat that should travel needs `Patrol` + `[UseWaterPatrolMode:true]` or `NauticalRoutes`.
- **Water pathing [HARD]** (MES 2.77.00, `c2e5df0`): the `WaterNavigation` autopilot mode (`AutoPilotSystem.cs:1234-1248`, needs the Water Mod API) runs an A* search (`WaterPathing.cs`) over 41 × 41 nodes 100 m apart around the grid (a 4 km square), re-planned every 15 s. A node counts as water only where the seabed is at least 75 m below the surface, hard-coded (`WaterPathing.cs:87-93`, `:220`), and nodes next to shallow ones are dropped. With no deep-water path the boat stops (`:123-124`, `:289-290`): boats on lakes or shallow seas don't move. There is no buoyancy or "water line" setting; the autopilot profile only sets speeds and tolerances as usual.
- **`NauticalRoutes` [HARD]** (2.75.03+, `6c93198`; not on the MES wiki): reads `[Routes:<file>]` lines from the Remote Control's CustomData and loads `Data\Routes\<file>` from the first loaded mod that has it (`NauticalRoutes.cs:324-356`, `ProfileManager.GetRoute`). The file is XML: a `<Route>` of `<Node>` elements, each with `<WorldX>`, `<WorldY>`, `<WorldZ>` (`Files/Routes.cs`). The boat takes the route with the node nearest to it, starts at that node in a random direction, loops it, and moves on to the next node within 150 m + `WaypointTolerance` (`NauticalRoutes.cs:144`).
- **Spawn Conditions**: Use `[MES Spawn Conditions]` with `[MustSpawnUnderwater:true]` (or `[CanSpawnUnderwater:true]`), `[MinWaterCoverage:]`/`[MaxWaterCoverage:]`, and for installations `[InstallationSpawnsOnWaterSurface:true]`/`[InstallationSpawnsUnderwater:true]` with `[MinWaterDepth:]`/`[MaxWaterDepth:]` (`MaxWaterDepth` defaults to `-1` = no maximum since MES 2.74.05; on 2.74.03-2.74.04 it defaulted to `0` and had to be set; see `spawning_and_conditions.md` §3.B).
- **Anti-Sinking Logic**: Ensure buoyancy tanks or flotation blocks are prioritized in defense triggers.

---

## 5. Kill Bounty Payouts (Workshop Mod)
MES has no per-NPC kill bounty. With the bounty mod (Steam Workshop [2812148664](https://steamcommunity.com/sharedfiles/filedetails/?id=2812148664)) loaded, `BountyOnKill=<credits>;` placed directly in a behavior profile sets what that NPC pays out when killed, so payouts can differ per behavior. **[SOFT]** (GVK practice; the mod reads the line, MES ignores it).

---

## 6. Torch Plugins & Server Compatibility

On dedicated servers running Torch or Magnetar/Pulsar plugins:

- **Grid Defender**: Suppresses low-speed collision damage while preserving high-speed missile damage. Ensure NPC collision evasion waypoints don't trigger false positives.
- **Voxel Clang Mitigation**: Falling or disabled aircraft must be despawned cleanly (`[ForceDespawn:true]`) rather than allowed to crash and penetrate terrain meshes, which traps rigid bodies in continuous Havok collision solver loops and craters sim-speed to 0.2.

