# AI Behaviors, Autopilot & Combat Systems

Architectural guide to RivalAI behavior trees, the behavior subclasses, Enenra's Role vs. CombatType state machine, autopilot configurations, and squad command networks.

---

## 1. AI Behavior Subclasses

Every RivalAI behavior profile (`[RivalAI Behavior]`) assigns a `[BehaviorName:<Subclass>]` that dictates the grid's core flight and engagement model:

| Subclass | Flight & Combat Logic | Primary Environment | Default Fallback Autopilot Profile |
| :--- | :--- | :--- | :--- |
| **`Passive`** | Stationary or drift; non-navigating. Used for stations, derelicts, and static stores. | All | none (a blank `AutoPilotProfile`; `Passive.cs` sets no default) |
| **`CargoShip`** | Flies straight between initial spawn and destination despawn waypoint. | Space / Planet | `RAI-Generic-Autopilot-CargoShip` |
| **`Escort`** | Holds a formation slot around a parent NPC. The parent's behavior lists the slots in `[EscortOffsets:]` and assigns them on escort request (`EscortSystem.cs`). Speed matching: §3C. Slots and Retreat: §3D. | Space / Planet | `RAI-Generic-Autopilot-Escort` |
| **`Fighter`** | High-speed interceptor; performs strafing runs, breakaway loops, and evasive rolls. | Space / Planet | `RAI-Generic-Autopilot-Fighter` |
| **`FighterPlane`** | Atmospheric attack plane; continuous diving runs, fixed weapons, forward-velocity climbing breakaway. | Planet | `RAI-Generic-Autopilot-Strike` |
| **`HorseFighter`**| Hybrid standoff fighter; orbits target at weapon range, making rapid firing passes. | Space / Planet | `RAI-Generic-Autopilot-HorseFighter` |
| **`Horsefly`** | Standoff skirmisher; maintains distance, orbits target, and fires turreted weaponry. | Space / Planet | `RAI-Generic-Autopilot-Horsefly` |
| **`HorseNautical`**| Hybrid naval vessel; standoff aquatic skirmisher adhering to water line. | Planet (Water Mod) | `RAI-Generic-Autopilot-Nautical` |
| **`Hunter`** | Relentless tracker; seeks out high-threat player grids across long distances. | Space / Planet | `RAI-Generic-Autopilot-Hunter-A` (primary) and `RAI-Generic-Autopilot-Hunter-B` (secondary) |
| **`Nautical`** | Water Mod naval vessel; water pathing on deep water only, holds position with no target ([`third_party_integrations.md`](third_party_integrations.md) §4). | Planet (Water Mod) | `RAI-Generic-Autopilot-Nautical` |
| **`NauticalRoutes`**| Water Mod vessel looping route files (`[Routes:]` in the remote's CustomData; [`third_party_integrations.md`](third_party_integrations.md) §4). | Planet (Water Mod) | `RAI-Generic-Autopilot-Nautical` |
| **`Patrol`** | Loops through a series of patrol waypoints; breaks off to engage on threat. | Space / Planet | `RAI-Generic-Autopilot-Patrol` |
| **`RouteNavigation`** | MES 2.78.00+: travels a network of nodes and routes from a mod's XML files ([`route_navigation.md`](route_navigation.md)). | Space / Planet | `RAI-Generic-Autopilot-RouteNavigation` |
| **`Scout`** | Reconnaissance craft; patrols waypoints, performs radar scans, calls reinforcements. | Space / Planet | `RAI-Generic-Autopilot-Scout` |
| **`Sniper`** | Extreme long-range artillery; maintains 2km–5km standoff distance with fixed weapons. | Space / Planet | `RAI-Generic-Autopilot-Sniper` |
| **`Strike`** | Heavy attack craft; approaches high, initiates high-speed diving run, breaks off. | Space / Planet | `RAI-Generic-Autopilot-Strike` |

> [!TIP]
> **Autopilot Fallback**: If an encounter does not define `[AutopilotData:<SubtypeId>]`, MES automatically falls back to the profile in the table above, set in each subclass's `SetDefaultTags()` (usually `RAI-Generic-Autopilot-<BehaviorName>`; not for `FighterPlane`, `HorseNautical`, `NauticalRoutes`, `Hunter` or `Passive`). Defining custom autopilot profiles is always recommended for fine-tuned combat performance.

---

## 2. Dynamic Behavior Subclass & Autopilot State Switching

MES natively allows an NPC grid to transition between passive navigation and combat states using action tags. Modders can construct state machines using native RivalAI tags:

```mermaid
flowchart TD
    Cruise["Cruising / Navigation State<br/>(Behavior: CargoShip / Patrol)"] -->|"Target Detected / Damage Taken"| Combat["Combat State<br/>(Behavior: Fighter / Strike)"]
    Combat -->|"Target Lost / Combat Timeout"| Cruise
```

> [!NOTE]
> Some community mods (such as `mes-shared-behaviors`) use custom strings (`[CustomStrings:Role,...]` / `[CustomStrings:CombatType,...]`) as arbitrary variable names to track states. These are user-defined string conventions, **not** native MES tags. The actual engine mechanisms doing the work are the native tags below.

> **`[AutopilotProfile:]` takes a slot (`Primary`, `Secondary`, `Tertiary`), not a profile name** (`ActionReferenceProfile.cs:264`). The slots are filled by `[AutopilotData:]`, `[SecondaryAutopilotData:]` and `[TertiaryAutopilotData:]` on the behavior profile (`AutoPilotSystem.cs:401/421/441`). Each swap also re-activates the autopilot from the new profile's tags (see section 6D, and `aircraft_behaviors_and_tuning.md` section 2).

### State Switching Implementation:
- **Transitioning to Combat**:
  Trigger on `[Type:Damage]` (with `[DamageTypes:Any]`, or it never fires) or `[Type:TargetNear]`:
  ```xml
  [RivalAI Action]
  [ChangeBehaviorSubclass:true]
  [NewBehaviorSubclass:Fighter]
  [ChangeAutopilotProfile:true]
  [AutopilotProfile:Secondary]
  [EnableTriggerTags:InCombat]
  [DisableTriggerTags:Cruising]
  ```
- **Returning to Cruising / Navigation**:
  Trigger on `[Type:NoTargetCheck]` or combat timeout:
  ```xml
  [RivalAI Action]
  [ChangeBehaviorSubclass:true]
  [NewBehaviorSubclass:CargoShip]
  [ChangeAutopilotProfile:true]
  [AutopilotProfile:Primary]
  [EnableTriggerTags:Cruising]
  [DisableTriggerTags:InCombat]
  ```

### Action Step Order & Switch Pairs [HARD]
Checked against MES `37455cf` (upstream master).
- **One action runs its steps in a fixed order, not in the order of its tags** (`ActionSystem.cs`): booleans and counters (85-149), `BroadcastCommandProfiles` (509), `AssignEscortFromCommand` (881), `ChangeTargetProfile` (1094), `OverwriteAutopilotProfile` (1777), `ChangeAutopilotProfile` (1786), `StopAllThrust` (1866), `SetCustomStrings` (1953), `ChangeBehaviorSubclass` (2025), `ResetCooldownTimeOfTriggers` (2985), `EnableTriggers` (2994), `DisableTriggers` (3004), `ManuallyActivateTrigger` (3014).
  - A trigger the action activates manually already sees the booleans and subclass that action set, so its conditions can test them.
  - Enable runs before Disable: an action that names the same trigger in both leaves it disabled.
- **Manual activation runs at once, with every check** (`TriggerSystem.cs:1095-1112`, `TriggerProfile.cs:383-420`): `UseTrigger`, `MaxActions`, the cooldown and the conditions all apply. A manual trigger on cooldown, or whose condition fails, does nothing and is not retried.
- **`ToggleWithTriggerProfile` flips only when the trigger actually runs** (`TriggerSystem.cs:1149-1152`). Two switch triggers that toggle each other ("to combat" enabled while patrolling, "to patrol" enabled in combat) stay in step only through their own runs.
  - **Fails as:** any other action that changes the subclass (a fly-away failsafe, an escort system, a KPL timeout) leaves the pair out of step. The unit is back in Patrol but "to combat" stays disabled, so `TargetNear` can't start combat again until something runs "to patrol".
  - **Fix:** route every state change through the pair. Give the switch triggers a `[Tags:]` and fire them with `[ManuallyActivatedTriggerTags:]`; the disabled one is skipped, so the tag reaches whichever switch is live. A trigger can carry several `[Tags:]` lines (`TriggerProfile.Tags` is a list).
  - **List the "to patrol" switch first [HARD]** (`ActionSystem.cs:3088-3101`): the tag loop walks the behavior's trigger list in order (`[Triggers:]` and `[TriggerGroups:]` in tag order, each group in its listed order) and reads `UseTrigger` as it reaches each trigger. If "to combat" comes first, it fires, turns "to patrol" on, and "to patrol" fires next in the same pass, so the tag always ends on patrol. With "to patrol" first, the tag ends in combat when the combat switch's conditions hold (for example `[HasTarget:true]`) and on patrol otherwise.

### Swapping an Autopilot into a Slot [HARD]
`[OverwriteAutopilotProfile:true]` + `[OverwriteAutopilotMode:<Primary|Secondary|Tertiary>]` + `[OverwriteAutopilotId:<autopilot SubtypeId>]` replaces the profile held in a slot at runtime (`AutoPilotSystem.cs:2379`, `AssignAutoPilotDataMode`).
- **[HARD] The swap sticks from MES 2.75.03 (PR #464).** The `Data` getter now copies the slot's stored profile ID into `State.<Slot>AutopilotId` before comparing, so a swapped-in profile is kept (MES `674bde8`).
- **[HARD code; SOFT seen in game on MES `49b3380`] Before 2.75.03 the swap does not stick.** `AssignAutoPilotDataMode` (`AutoPilotSystem.cs:2386-2402`, MES `a1895d9`) sets the slot's profile but not its ID. The `Data` getter (`:90-130`) reloads the slot from its ID whenever the two differ, and the IDs come from `[AutopilotData:]` / `[SecondaryAutopilotData:]` / `[TertiaryAutopilotData:]` at behavior setup (`:396-452`). So the next autopilot update puts the old profile back; a Secondary or Tertiary slot that started empty falls back to Primary. Only a Primary slot that had no `[AutopilotData:]` keeps the swap. On those builds, declare every profile you need in a slot and switch with `[ChangeAutopilotProfile:true]`.
- It only stores the profile; it doesn't switch to it. It runs before `ChangeAutopilotProfile` in the same action, so one action can load a slot and switch to it.
- An unknown ID is ignored silently (`:2383`).
- Use it when a grid needs more than three autopilots, e.g. a jump or landing profile that borrows a slot and puts the slot's usual profile back afterwards.
- **[HARD] Action overrides outlive any profile change.** `[ChangeAutopilotSpeed:true]` + `[NewAutopilotSpeed:]`, `[ChangeAutopilotMinAltitude:true]` + `[NewAutopilotMinAltitude:]` and `[DisableAutopilot:true]` write to the autopilot state, not the profile (`ActionSystem.cs:330`, `:355`, `:1918`), and the state value wins while it isn't -1 (`AutoPilotSystem.cs:175-176`, MES `49b3380`). Neither `ChangeAutopilotProfile` nor this swap resets them, and they are saved with the grid. Set -1 (or `[EnableAutopilot:true]`) when the new profile's values should apply. **[SOFT]** Seen in game: a 25 m/s override held after the slot changed to a 120 m/s profile and through a save and reload, and the plane sped up once the override was set to -1.
- Not checked: whether a swapped slot survives a save and reload.

---

## 3. Autopilot Deep Dive (`[RivalAI Autopilot]`)

### A. Collision Evasion & Planet Flight Rules
- `[UseVelocityCollisionEvasion:true]` (default true) **[HARD]**: when the velocity ray predicts a hit within `CollisionTimeTrigger` s, MES flies to an evade point `CollisionEvasionWaypointDistance` (300 m) out, in whichever of the six directions has no hit inside that distance and lies closest to the waypoint (`AutoPilotSystem.cs:1038-1062, 1333-1420`, MES `49b3380`). In gravity it ignores terrain: only grids, safe zones, shields and players trigger it. Its one terrain case, `CalculateFallEvadeCoords`, fires only when moving within 15° of straight **up**, despite the name. Near the ground the Down ray hits terrain inside 300 m, so Down is never chosen; Up is one of the clear candidates, picked when it is the closest to the waypoint (**[SOFT]** how often is untested).
- **Offset re-roll on any hit [HARD]**: `Patrol`, `Horsefly`, `HorseFighter`, `HorseNautical`, `Sniper` and `Vulture` pick a new offset waypoint when the velocity ray hits anything, terrain included, before the current waypoint and within 15° of it (`IsWaypointThroughVelocityCollision`, `AutoPilotSystem.cs:2362-2375`; e.g. `Horsefly.cs:153`). `UseVelocityCollisionEvasion` doesn't turn it off. The behavior-profile tags `[CollisionTimeTrigger:]` (5 s) and `[MinimumSpeedForVelocityChecks:]` (1 m/s) gate it (`CollisionResult.cs:215`); `[MinimumSpeedForVelocityChecks:1000]` switches it off, along with velocity evasion. The MES General log prints "Horsefly Velocity Through Collision, Getting New Offset" when it fires. **[SOFT]** (field-tested) the wandering this suggests did not show: hover rovers on large dunes, on the defaults, kept their waypoints in patrol and in combat, and a copy with the check off looked no different. Add `[MinimumSpeedForVelocityChecks:1000]` only when a unit is seen re-picking its waypoint before it arrives.
  - **What the velocity ray sees of a planet [HARD]** (MES master `afd07fb`): one straight line along the grid's velocity from the Remote Control, sampled every 50 m from 50 m out to 1,000 m (`CollisionSystem.cs:74-76`, `AutoPilotSystem.cs:2076-2100`). A sample counts as terrain when it lies below the planet's heightmap surface at that spot (Keen `MyPlanet.GetClosestSurfacePointGlobal`, the shape provider), so voxel edits, holes and player-built ramps aren't seen (`CollisionResult.cs:486-520`). Ground under or beside the NPC is never sampled: it counts only when the velocity points into it (descending, sliding off a dune face).
  - **It can't tell ground the NPC will ride over from ground it would hit [HARD]**: there is no ride or hover height and no slope test, so for a low unit the straight line meets the next rise, or the floor at the foot of a slope it is going down, as a collision.
  - **Firing window [HARD]**: the hit is reported one sample short, never under 50 m (a first sample in terrain at 50 or 100 m both report 50 m, `CollisionResult.cs:505`). The re-roll needs reported distance / speed < `CollisionTimeTrigger` (`CollisionResult.cs:192-215`), the reported distance under `DistanceToCurrentWaypoint`, and the velocity within 15° of that waypoint (`AutoPilotSystem.cs:2365-2378`). So on the 5 s default terrain never fires below 10 m/s; from 10 to 20 m/s only ground entered within 100 m counts, and each further 10 m/s adds 50 m.
  - **Hover step length decides it [HARD]**: with `[UseSurfaceHoverThrustMode:true]` the current waypoint is the hover step point (`AutoPilotSystem.cs:1984`, distance at `:584`), so `HoverPathStepDistance` caps the check. At 50 m or less it can barely fire on terrain; at 76-150 m it fires whenever the line enters the ground within about 100-150 m. Without hover mode the current waypoint is the planet-path point, often the far offset, so nothing caps it.
  - **No tag separates terrain from grids [HARD]** (master `a4d5c99`): `MinimumSpeedForVelocityChecks` and `CollisionTimeTrigger` gate `CollisionImminent` for every hit type (`CollisionResult.cs:212-217`), so they also drop grid, shield and safe-zone hits from the re-roll, velocity evasion (`AutoPilotSystem.cs:1041`) and the Strike/FighterPlane run break (`FighterPlane.cs:252`). Nothing filters terrain by slope or height. `CollisionUseVelocityCheckCooldown` and `CollisionVelocityCheckCooldownTime` are declared but never parsed (`CollisionSystem.cs:16-17`).
  - **Partial workaround [HARD] mechanism, [SOFT] value**: terrain is never reported under 50 m but grids report their true distance, so a short `[CollisionTimeTrigger:]` (an int) drops terrain hits below 50 m/s divided by the trigger (25 m/s on 2, about 17 on 3) while still catching grids. Cliffs are lost the same way as dunes.
    - **The new offset comes up to 1 s after the trigger [HARD]**: these behaviors check the ray only in their main pass, which runs at most once a second (`CoreBehavior.cs:440-443`, master `8be6d64`), so the re-roll lands anywhere from the trigger time down to about 1 s less before contact. In field runs it landed up to 0.45 s later still (cause not pinned).
    - **[SOFT] Field result** (small-grid hover rover at 30-37 m/s, a wall across its path, 2026-12-07): on 2 the new waypoint came 0.6-1.1 s out, the rover turned only 8-14° and hit the wall in 4 of 4 runs, so 2 only stops a second ram. On 3 it came 1.5-3.5 s out and the rover cleared the wall or drove round it in 4 of 5 runs; the 1.5 s run still hit once. Suggestion: 3 for a fast ground unit that must steer round grids. Neither value stops a fast wheeled unit re-picking every few seconds on dunes above about 25 m/s.
  - **[SOFT]** The fix needs MES: an opt-in autopilot tag that counts a planet hit in `IsWaypointThroughVelocityCollision` only where the ground is steeper than a set slope (sampled every 10 m around the hit), leaving grid hits and the other rays untouched. MES has no such tag.
- `[CollisionEvasionWaypointCalculatedAwayFromEntity:true]`: Generates evasion waypoints away from the obstacle rather than toward target.
- **`[UseSurfaceHoverThrustMode:true]` vs `[FlyLevelWithGravity:true]` are different switches [HARD]** (the shared word "hover" misleads: the tag does not select MES's `CalculateHoverThrust` routine):
  - `UseSurfaceHoverThrustMode` is mainly **pathing**. In gravity with planetary pathing, the waypoint becomes a step `HoverPathStepDistance` ahead at `IdealPlanetAltitude` above the ground, with a cliff check, instead of the safe-altitude planet path (`AutoPilotSystem.cs:1216-1219, 1942-1983`); the pull-down to the surface at `:2032-2047` (`SetMaxAltitude`) is never called. Its only thrust effect is relaxing `MaxVerticalSpeed` inside the hover routine (`ThrustSystem.cs:321-331`).
  - `FlyLevelWithGravity` / `LevelWithGravityWhenIdle` switch on the `LevelWithGravity` mode: pitch aims at level instead of at the waypoint (`RotationSystem.cs:187-192`), and in gravity with `ThrustForward` MES runs `CalculateHoverThrust` instead of `CalculateDirectForwardThrust` (`ThrustSystem.cs:70-76`). Only that routine holds altitude with up/down thrust, reads `MaxVerticalSpeed` and `HoverUpAngle`, and cuts thrust on tilt (§6C item 4). Without it, MES commands forward/backward thrust only (`ThrustSystem.cs:190-261`).
  - The code does not forbid combining them. **[SOFT]** On ground vehicles keep fly-level off: it lifts wheels on slopes (§6C.3) and drove a leveled hover NPC's nose into rising ground on hills.
- **Pitch Lockout Trap (`[FlyLevelWithGravity]` / `[LevelWithGravityWhenIdle]`) [HARD]**:
  > [!CAUTION]
  > **Pitch Lockout**: Never enable `[FlyLevelWithGravity:true]` or `[LevelWithGravityWhenIdle:true]` on craft that need to pitch their nose (aircraft, dive bombers, fixed-weapon gunships, snipers). In `RotationSystem.cs:187`, `LevelWithGravity` forces gyro pitch to align solely with the planetary horizon, completely bypassing target pitch. Furthermore, `[LevelWithGravityWhenIdle:true]` suffers from a state-bleed bug in `ActivateAutoPilot()` that permanently latches `LevelWithGravity` into combat modes across `FighterPlane`, `Strike`, `Sniper`, and `HorseFighter`. Details: §6.D.
- **`[LimitPitchTurning:true]` [HARD]** (default `false`; 2.75.03+, `4c28907`, PR #453): when the target or waypoint is behind the grid, pitch is capped so the grid turns with yaw instead of looping or flipping, and nose-down pitch is skipped while the target is behind, so it does not dive during the turn (`RotationSystem.cs`, the non-level branch). It does nothing with `[FlyLevelWithGravity:true]` or `[LevelWithGravityWhenIdle:true]`, which already lock pitch. Use it on rovers, hovercraft, aircraft and ships that should swing round rather than loop; it works in gravity and in space. Before this build the tag does not exist and is ignored. **[SOFT]** (inferred from the code after one climbing spiral seen in game) Only nose-up pitch is left while the target is behind, and on a banked aircraft part of that pitch points up, so a turn toward a target behind it climbs. Two fighters that keep turning at each other (a break turn at a chaser is that case every time) can spiral upward without limit. An `[AltitudeCheck:true]` + `[MaxAltitude:]` condition on the trigger that starts the break does not cap it: it stops new breaks, not one already going, and an attack run at a target that circles at the same speed never gets inside its breakaway distance (seen past 7 km). Limit the run time instead (`aircraft_behaviors_and_tuning.md`, run end).

### B. Combat Maneuvers & Firing Passes
- `[UseProjectileLeadPrediction:true]`: Calculates target angular velocity and projectile velocity to lead shots.
  - **[HARD] Vanilla guns:** up to 2.78.00 it does nothing for them, because MES reads their ammo speed as 0 and skips the lead (`AutoPilotSystem.cs`, `if (ammoVel > 0)`); WeaponCore guns are led correctly. Fixed on master `bbf4c98`, not released yet, so expect vanilla fixed-gun NPCs to hit moving targets more often after the update.
  - **[HARD] Escorts:** from 2.75.03 (`1ec9445`, PR #445) the lead step is skipped while the grid is escorting, so escorts hold their slot. Up to 2.75.02 the lead point replaced the slot waypoint whenever an escort with fixed guns had a moving target, and it left formation unless the escort's profile set `[UseProjectileLeadPrediction:false]`.
- `[AllowStrafing:true]`, `[StrafeMinDurationMs:3000]`, `[StrafeMaxDurationMs:6000]`: Lateral thruster bursts during combat.
- **Strafing near the ground [HARD]** (`ThrustSystem.cs:538-684`): a strafe's vertical part starts as Up and is reversed to Down only if Up is blocked and Down is clear within `StrafeMinimumTargetDistance` (250 m); both blocked drops it. On a planet the Down ray hits terrain inside that distance, so a vertical strafe always goes Up, and below `MinimumPlanetAltitude` every strafe also gets an Up component (`:662-684`). Unlike the velocity ray, the six strafe rays follow the grid's own axes, so ground below and beside does count: within 100 m of the ground the Down ray reports 50 m, so Down is blocked whenever `StrafeMinimumTargetDistance` is 50 or more, and a side ray meets rising dunes or, on a rolled grid, flat ground at roughly ride height / tan(roll) (**[SOFT]** geometry, inferred). While strafing MES skips collision evasion, offsets and planet/hover pathing (`AutoPilotSystem.cs:1030-1034`), so nothing holds altitude and a strafing ground unit ratchets upward or fights its hover thrusters. `StrafeMinimumTargetDistance` is also the standoff distance, so lowering it to stop terrain blocking strafes lets the unit close in.
- **Strafes with no ground direction [HARD]** (`ThrustSystem.cs:540`, `Fighter.cs:185`): each strafe rolls X, Y and Z with `Rnd.Next(-1, 2)`, so about 1 pick in 9 has neither a side (X) nor a forward (Z) part, more when the rays or a target closer than `StrafeMinimumTargetDistance` within `StrafeMinimumSafeAngleFromTarget` negate one. On a planet such a pick is Up or nothing, and `Fighter` engages with `RotateToWaypoint | Strafe | WaypointFromTarget` (no forward thrust), so a ground unit stands still facing its target for the whole strafe, however strong its thrusters. Keep `[StrafeMaxDurationMs:]` near the default 1500 (2000 at most) on ground units. **[SOFT]** In setk runs 16% of 436 picks had no ground part; with a 1-5 s strafe and the target within `StrafeMinimumTargetDistance`, back-to-back picks stopped a rover for up to 10.5 s, and with the target 2 km off the longest stop was 1-2 s.
- `[AttackRunDistancePlanet:600]`, `[AttackRunBreakawayDistance:100]` (autopilot profile tags): distance thresholds for `Strike`/`FighterPlane` attack runs and breakaways. The `[StrikeBeginPlanetAttackRunDistance:]` / `[StrikeBreakawayDistance:]` behavior-level tags are ignored whenever an autopilot profile is attached (`Strike.cs:22-25`). `[AttackRunMaxTimeTrigger:<seconds>]` ends each run after that long (MES 2.77.01+, PR #482, `201418b`; 2.77.00 and earlier never parse it). See `aircraft_behaviors_and_tuning.md` section 1.
- `[BarrelRollMinDurationMs:2000]`, `[BarrelRollMaxDurationMs:3000]`: Evasive corkscrew rolls when targeted by hostile lock.
- `[RamMinDurationMs:6000]`: Emergency kamikaze ramming maneuver when severely damaged.

### C. Speed & Altitude Clamping
- Speed restoration: Using `-1` in `[ChangeAutopilotSpeed:true]` + `[NewAutopilotSpeed:-1]` and `[ChangeAutopilotMinAltitude:true]` + `[NewAutopilotMinAltitude:-1]` cleanly restores the default autopilot values from the profile!
- **Escort speed matching** *(tags parsed since MES 2.74.04; before, they were ignored and the defaults always applied)* — `[RivalAI Autopilot]` tags for `Escort` behavior (`Escort.cs`):
  - `[EscortSpeedMatchMaxDistance:<double>]` (default `150`): within this distance of its escort waypoint, if the parent is slower than the escort's `IdealMaxSpeed`, the escort's max speed is capped to the parent's current speed.
  - `[EscortSpeedMatchMinDistance:<double>]` (default `25`): **[HARD]** from 2.75.03 (`29bb902`, PR #444), within this distance the escort's speed is limited to the parent's current speed, and between it and `EscortSpeedMatchMaxDistance` the limit scales from the parent's speed up to `IdealMaxSpeed`. Up to 2.75.02 it had no effect: MES computed the scaled speed but never used it.
  - **[HARD] The cap outlives the Escort behavior.** It is the autopilot state's `MaxSpeedOverride` (the action-override rule above), and only `Escort.cs` clears it, so it stays when the grid leaves Escort for another subclass: an escort that leaves its slot to fight keeps the parent's speed. Add `[ChangeAutopilotSpeed:true]` + `[NewAutopilotSpeed:-1]` to the action that leaves the slot. **[SOFT]** Seen in game: escorts that left a 50 m/s parent held about 50 m/s on a Horsefly profile with `IdealMaxSpeed` 120.
  - Aircraft escorts need far larger values than ground escorts: see [aircraft_behaviors_and_tuning.md](aircraft_behaviors_and_tuning.md) §7.
  - `[EscortUsesRelativeDampening:bool]` (default `false`): once within 250 m of the parent, the escort dampens relative to the parent grid. Useful for convoy escorts that drift at speed. **[SOFT]** On aircraft escorts it looks wrong: a wing that passes its slot turns around and flies backwards to reach it.
    - **[HARD] Cleared from MES 2.75.00 (PR #404).** `Escort.cs` sets `RelativeDampeningEntity` to the lead once within 250 m. It is now reset to `null` when the parent fails validation (`Escort.ApproachWaypoint`) and when the grid leaves the Escort subclass (`CoreBehavior.AssignSubClassBehavior`).
    - **Before 2.75.00 it was never undone.** Per the decompiled SE (1.210.014) the game clears it only when a player toggles dampeners, the lead closes, or a 100 m range check that runs only while a ship controller is in control; setting `DampenersOverride` (what `[ChangeInertiaDampeners]` does) does not clear it. **Fails as** (older builds): a unit that joins an escort and later returns to patrol keeps damping relative to its old lead, kilometres away. **[SOFT]** On those builds, turn it off on autopilot profiles for units that can leave escort duty.

### D. Escort Slots & the Retreat Trap [HARD]
Checked against MES `b8f86a2` (upstream master); `Escort.cs` and `EscortSystem.cs` are identical in the GV-Server-Mods fork `5fd61d1`. Upstream: MeridiusIX/Modular-Encounters-Systems#388 (slot release); GVK-Settings#699.
- **From MES 2.75.02 (`d67896e`, PR #408) slots can be freed:**
  - `ProcessEscortRequest()` first runs `CleanUpEscorts()`, which drops every entry whose `ValidationCheck()` fails (parent or child behavior gone or not `IsAIReady()`). A dead escort no longer holds its slot.
  - `[LeaveEscortSlot:true]` (RivalAI Action, on the escort) marks its entry invalid, removes it from the leader, clears its `ParentEscort` and its relative dampening. Run it when an escort leaves for Patrol/Horsefly; a living escort that only changes subclass still holds its slot.
  - When a former escort is assigned to a new leader, its entry on the old leader is removed.
  - Still true: a request is refused with "Requestor Already Has Closer Parent" while the old parent is valid and closer, so leave the old slot first.
- **Up to 2.75.01, slots are never freed while the escort is alive.** `EscortSystem` removed an `ActiveEscorts` entry only in `InitializeEscorts()` (once, at behavior init), and `ProcessEscortRequest()` counted used offsets without validating them, so a dead escort held its slot too. **Fails as**: a parent with one `[EscortOffsets:]` entry takes one escort per behavior init and then logs "No Available Offsets To Assign Escort To". On those builds plan for one-shot slots, or count on a reload.
- **A refused request sends no reply.** `AssignEscortFromCommand` only logs the result. If the parent's action also broadcasts a reply command, the requester gets it even when no slot was assigned. Gate the reply: `[MatchReceiverEscort:true]` (MES 2.75.00+: the receiver must be an active Escort whose leader is the sender; see §5B2), or only reply when your own state says a slot is free. Or let the requester check: `Escort.cs` raises `BehaviorTriggerA` on its first tick with a valid parent, so a short timer (well under `WaypointWaitTimeTrigger`) that a `BehaviorTriggerA` trigger cancels can send a slotless requester back before Retreat.
- **Escort Retreat is one-way.** In `WaitingForTarget` with no valid parent, `Escort.cs` goes to `BehaviorMode.Retreat` once `AutoPilot.Data.WaypointWaitTimeTrigger` seconds have passed (default 5), and nothing in `Escort.cs` leaves Retreat; the grid despawns when the nearest player is beyond `RetreatDespawnDistance`. A profile with `WaypointWaitTimeTrigger:0` retreats on the first tick without a parent. Only `ChangeBehaviorSubclass` (which resets `Mode` to `Init`) gets a unit out. Fixes: keep the wait above the request/reply round trip (about 2 s with the usual 60-tick command delays) and add a timer that returns to Patrol sooner; or keep the unit in Patrol until the slot is confirmed.
- **A subclass change keeps the slot.** `ParentEscort` lives in `StoredSettings`, which `ChangeBehaviorSubclass` does not reset, and `SetDefaultTags()` (which swaps in `RAI-Generic-Autopilot-Escort`) runs only for the first subclass a behavior is given, not when it converts to Escort later. So a unit assigned a slot while still in Patrol can convert to Escort with its parent already valid.
- **`BehaviorTriggerA`/`B` on Escort**: A is raised when a valid parent is found (entering `ApproachWaypoint`), B when a valid parent stops being valid during approach. B is not raised for a unit that never had a parent.

### E. Offset Direction: `OffsetMaxAngleFromTarget` [HARD]
Checked against MES `5d78bb8` (upstream master). Applies to every subclass that flies to an offset around its target (`OffsetWaypoint` mode): Horsefly, HorseFighter, Strike, FighterPlane.
- **What it's for:** keeping the offset on the grid's own side of the target. With the default `180` the offset direction is level and random, so a grid often crosses right over or in front of its target to reach an offset on the far side, and can run into it on the way. Below `180` the direction is drawn from a cone around the line from the target to the grid, at most this many degrees off it (`AutoPilotSystem.cs` `OffsetWaypointGenerator`, added in `bb746bf`). The source comment: 180 can fly past the target, 90 comes close, 10 keeps its distance. **[SOFT]** (playtest) `90` stops most of the crossing and ramming.
- **Fixed in 2.75.03 (`5d78bb8`, PR #449):** the cone direction is picked only when a new offset is requested, it is levelled on planets like the default pick, and FighterPlane's after-breakaway offset keeps its flight direction. In game the offset point now holds still until the next run, and NPCs fly noticeably steadier.
- **Up to 2.75.02** (what the code did; how visible it is depends on the grid's turn rate):
  - **Redrawn on every autopilot cycle.** `CalculateCurrentWaypoint()` calls `OffsetWaypointGenerator()` on every cycle in `OffsetWaypoint` mode (`AutoPilotSystem.cs:578`, `:1206`), about 3-4 times a second (`BehaviorManager.cs` runs a cycle every 15 idle ticks plus its processing ticks). The level default pick runs only when a new offset is requested (`:1450-1526`); the cone pick sits outside that check, so each cycle draws a new random direction while the distance and altitude stay. The grid steers toward a point that keeps jumping around the target. The near-side effect still holds because every draw is on the grid's side: a 90° cone averages out to the target-to-grid line at half the offset distance.
  - **Not level.** The cone is 3D (`VectorHelper.cs:102`) and the offset distance is applied along it (`AutoPilotSystem.cs:1597`). At `90` a draw can point steeply up or down: a 30° tilt on a 1,500 m offset puts the point 750 m above the target, and a downward tilt goes underground and is pushed up to the terrain floor. Aircraft chase the point up and down; ground units can't follow it at all.
  - **Replaces FighterPlane's after-breakaway offset.** At breakaway FighterPlane asks for an offset straight ahead along its velocity, but that call only sets flags and returns (`:1437-1446`); the per-cycle call that builds the offset passes `keepInDirectionOfVelocity:false`, so the cone check at `:1534` runs and the next line-up point lands on the plane's side of the target instead of ahead of it.
- **Choosing a value:** with the fix, `90` is a good default for ground units and fighters that shouldn't cross their target. On 2.75.02 and earlier, use `90` or lower only when crossing or ramming is the bigger problem, and `180` for a steady flight to one point.

### F. Aircraft Flight Model (`[UseAircraftFlightModel:true]`) [HARD]
Merged in MES `fc5cb29` / `6c61bba` (PR #390, Villanor). Adds an optional flight model for gyro-steered aircraft in gravity. Switched on per autopilot profile with `[UseAircraftFlightModel:true]` (default `false`). With this flag `false`, no flight model logic runs. All tags below are read only when it is `true`:

- **`[MaxAngleFromVelocity:<double>]` (0–180°, default `180` = off)**:
  Limits how far the grid's nose can point away from its flight velocity vector, preventing planes from sliding sideways during aggressive turns (`AircraftFlightModel.cs:56-82`).
  - At speed > 1 m/s: starting at 60% of the limit, outward rotation away from the flight vector is faded out linearly (`worldRate -= away * outward * (1 - keep)`).
  - If the angle exceeds the limit, an active restorative rotation of 3x the excess angle in rad/s is applied back toward the velocity vector. Roll is unaffected.
  - Recommended for winged aircraft: `20` to `35`. Separate from `AngleAllowedForForwardThrust` (which only controls forward thrust gating).
- **`[RollIntoTurnsMultiplier:<float>]` (default `0` = off)**:
  Banks the aircraft into turns in gravity like an airplane (`AircraftFlightModel.cs:100-139`).
  - Calculates horizontal heading error (angle between nose and target/waypoint on the gravity plane).
  - Commanded bank angle = `RollIntoTurnsMultiplier * headingError`, clamped to `[-MaxBankAngle, MaxBankAngle]`.
  - Stays smooth when `LimitSpeed` cuts yaw commands. Negative values roll the grid in reverse. Has no effect outside gravity.
  - Recommended: `0.5` to `1.2`.
- **`[MaxBankAngle:<double>]` (0–89°, default `45`)**:
  Caps the maximum bank angle commanded by `RollIntoTurnsMultiplier`.
  - **Lift in a bank [SOFT reasoning, matched in game].** Banking tilts the belly lift thrusters: altitude is then held by belly thrust × cos(bank) plus the low-side thrusters × sin(bank). A craft with 12 belly and 6 side thrusters of one size keeps about 106% of its level lift at 45°, 93% at 60° and 52% at 89°. Hover engines push only near the ground, so leave them out at flight altitude. Past the point where it can't hold altitude the craft sinks, and `MaxAngleFromVelocity` then pulls the nose toward the sinking flight path (`AircraftFlightModel.cs:56-80`), which looks like a nose-dive.
  - **Yaw in a bank [HARD geometry].** Yaw turns the nose about the grid's own up axis, so on a banked grid it also swings the nose down. A turn driven mostly by yaw (a low pitch multiplier, or a target behind the grid) sinks the nose.
  - **Banking in level mode stalls the climb [HARD].** With `FlyLevelWithGravity` or `LevelWithGravityWhenIdle`, a bank past `HoverUpAngle` (default 10°) cuts all up and forward thrust (§6C item 4). Worse, the yaw toward a waypoint far above reads mostly the bank, not the heading: `CalculateGyroRotation` compares the angles from the grid's left and right axes to the waypoint (`RotationSystem.cs:179-184`), and the raised wing is the nearer one, so the grid yaws away from its target. The heading error then never shrinks and the bank never eases. Planetary pathing puts the climb waypoint 50 m ahead and at `IdealPlanetAltitude` above the terrain (`AutoPilotSystem.cs:2066-2074`), so a grid that must climb far banks, loses thrust and wobbles in place. This matches a cargo ship (2 km cruise, 15° cap) that wobbled in place instead of climbing, and climbed normally once banking was off (**[SOFT]** field-tested). Leave `RollIntoTurnsMultiplier` at 0 on level-mode profiles that climb far; elsewhere keep `MaxBankAngle` below `HoverUpAngle`.
  - **Field-tested on small fighters (suggestion):** `MaxBankAngle` 45 in combat (60 on patrol), `MaxAngleFromVelocity` 60 instead of 35 on every profile of the craft and its escorts, which stopped most dives, and a pitch multiplier above yaw (2.5 against 1) on the combat profile.
- **`[ReturnToLevelMultiplier:<float>]` (0–1, default `0` = off)**:
  Smoothly rolls the aircraft back to wings-level in gravity when the autopilot is not actively steering toward a waypoint/target and commands no yaw or roll (`AircraftFlightModel.cs:141-169`).
  - Has a 3° dead zone. Scaled by horizontal wing alignment; fades out between 90° and 150° of bank so near-inverted craft are not violently flipped.
  - Recommended: `0.1` to `0.4`.
- **`[ReturnToLevelSpeedCutOff:<double>]` (m/s, default `10`)**:
  Disables `ReturnToLevelMultiplier` below this speed (default 10 m/s) so aircraft parked or landed on slopes/runways do not roll themselves over.
- **`[MaxRotationStep:<double>]` (rad/s, default `0` = off)**:
  Caps the gap between the grid's current angular velocity and the newly commanded one (`AircraftFlightModel.cs:84-98`). It is the fix for Keen's gyro ramp and is useful on **every** gyro-steered NPC, ground vehicles included: see §3G, which also gives the value (suggested start `0.5`).

### G. Gyro Turn Authority: Keen's Override Ramp [HARD]
Most NPCs turn far weaker than their gyros allow, and more gyros or a bigger rotation multiplier barely help. The cause is Keen's gyro ramp combined with how often MES rewrites the override. The fix is a flight model tag most modders would never put on a rover.

**What MES asks for, per axis:** every 15 ticks (0.25 s, `BehaviorManager.cs:152`) the raw request is the axis's angle error in radians, or a flat `2π` (small grid) / `π` (large grid) once the error reaches `RotationSlowdownAngle` (default 70°) (`RotationSystem.cs:85-125`). `LimitSpeed` zeroes an axis already turning faster than `MaxRotationMagnitude` (default 6.28), and with `[LimitRotationSpeed:true]` also faster than the raw error (`RotationSystem.cs:272-288`): **`MaxRotationMagnitude` is a cutoff on the actual turn rate, not a cap on the request**, so the rate hovers around it. The result × `RotationMultiplier` × the axis multiplier is written to the gyros when it changed (`GyroscopeProfile.cs:72-156`).

**What Keen's gyros do with it** (`MyGridGyroSystem.UpdateOverrideAccelerationRampFrames`): each write resets the ramp (`MarkDirty` → `RecomputeGyroParameters`). The ramp length comes from the **gap** (target − current angular velocity, three axes combined): `(int)(gap² × 48.23) + 1` frames, or **120 frames once the gap exceeds π/2**. Each frame asks for `gap × 60 / framesLeft` of acceleration, clamped to the gyros' torque, so an unclamped gap closes exactly when the count runs out. MES rewrites every 15 frames, so a longer ramp is cut off and restarted:

| Gap (rad/s) | Ramp | Closed before the next write | Rate gained per write |
|---|---|---|---|
| 0.25 | 4 frames | all | 0.25 |
| **0.5** | **13 frames** | **all** | **0.5** |
| 1.0 | 49 frames | ~30% | ~0.31 |
| 1.5 | 109 frames | ~14% | ~0.21 |
| ≥ 1.57 | 120 frames | ~12.5% | ~0.12 × gap |

Without a step limit the gap is the whole request whenever the grid starts from rest or reverses, usually well past 0.5. So **extra gyros change nothing** (the ramp never asks for full torque), modders **crank multipliers** to brute-force a firmer push (past 1.57 the push grows with the gap; requests near 1–1.5 rad/s are the weakest), and **pitch and roll corrections take part of the gap** yaw could use.

**The fix:**
```
[UseAircraftFlightModel:true]
[MaxRotationStep:0.5]
[LimitRotationSpeed:false]
```
- `MaxRotationStep` is read only through the flight model (`RotationSystem.cs:346` → `AircraftFlightModel.cs:21-32, 84-98`). It clamps the command to `current ± step`. With the other flight model tags at their defaults (`MaxAngleFromVelocity:180`, `RollIntoTurnsMultiplier:0`, `ReturnToLevelMultiplier:0`) the flight model computes the normal request and adds only this clamp, so it is safe on ground vehicles.
- **0.5** is just under the largest gap that closes in one write (~0.54): the fastest change in turn rate (≈2 rad/s²) at full gyro strength. Lower stays firm but builds the rate more slowly; **higher is strictly worse** (a weaker push, so the NPC drifts off heading). To make an NPC turn slower, lower `MaxRotationMagnitude`, not the step.
- `LimitRotationSpeed` still runs on this path and keeps zeroing the request mid-turn; turn it off.
- **Braking is limited the same way**: the command can only fall by the step per write, and the gyros hold that rate even if friction would stop the grid sooner. A fast top rate therefore overshoots or spins; the tuning below sizes it.

**Tuning `MaxRotationMagnitude` and the multiplier [SOFT]:**
1. **Pick the top turn rate ω** and set `MaxRotationMagnitude` to it. Rough feel: 0.5 rad/s sluggish, 1 normal, 1.5 agile, 2+ snappy.
2. **Set the axis multiplier from the table**, which assumes braking at the step limit: stopping from ω takes θstop ≈ ω² / (8 × step) radians, and braking starts at an error of ω / multiplier, so **multiplier ≤ ω / (θstop + 0.25 × ω)** stops on the heading after the 0.25 s reaction. About 1.5× the table value still gives only a small overshoot.
3. **Adjust by eye in game:** swings past the heading → lower the multiplier; spins in circles → lower `MaxRotationMagnitude`; stalls short of the heading on small corrections (wheel friction) → raise the multiplier.

| ω (rad/s) | θstop at step 0.5 | Multiplier for no overshoot |
|---|---|---|
| 0.5 | 4° | 2.7 |
| 1 | 14° | 2 |
| 1.5 | 32° | 1.6 |
| 2 | 57° | 1.3 |

Large grids are often torque-limited (gyros too weak for their inertia): they stop more slowly than the table assumes, so start below its multiplier. Field test: a small-grid wheeled rover on `LimitRotationSpeed:true`, yaw 5–10 and no step was sluggish and gained nothing from doubling its gyros; step 2 was no better. At step 0.5 it spun in circles at `MaxRotationMagnitude:4` and yaw 10, and held heading well at 1 and yaw 3 (1.5× the table's 2).

**After an SE update that changes NPC turning**, re-check `UpdateOverrideAccelerationRampFrames` first: everything above rests on its constants.

---

## 4. Target Acquisition & Prioritization (`[RivalAI Target]`)

```xml
<EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">
  <Id>
    <TypeId>Inventory</TypeId>
    <SubtypeId>ModPrefix-Target-CombatFighter</SubtypeId>
  </Id>
  <Description>
    [RivalAI Target]
    [UseCustomTargeting:true]
    [Target:PlayerAndBlock]
    [BlockTargets:Guns]
    [BlockTargets:Thrusters]
    [BlockTargets:Power]
    [GetTargetBy:ClosestDistance]
    [MaxDistance:4000]
    [MatchAllFilters:Relation]
    [MatchAllFilters:Powered]
    [MatchAllFilters:OutsideOfSafezone]
    [Relations:Enemy]
  </Description>
</EntityComponent>
```

- **[HARD] `[UseCustomTargeting:true]` is the master gate**: `TargetingSystem.cs:268` returns before any target acquisition when it is `false` (the default), so a Target profile without it never selects a target.
- **`[Target:]`** (`TargetTypeEnum`): `Player`, `Grid`, `Block`, `PlayerAndGrid`, `PlayerAndBlock`, `Coords`, `Entity`, `Override`. Default `None`.
- **`[BlockTargets:]`** (`BlockTypeEnum`, repeatable): with a `Block` target type, focuses fire on block categories such as `Guns`, `Turrets`, `Thrusters`, `Power`, `Gyros`, `Controllers`, `Antennas`, `JumpDrives`, `Shields`, `Production`.
- **`[GetTargetBy:]`**: `ClosestDistance` (default), `FurthestDistance`, `HighestTargetValue`, `LowestTargetValue`, `Random`.
- **`[MaxDistance:]`**: Default 12000 m.
- **`[MatchAllFilters:]` / `[MatchAnyFilters:]` / `[MatchNoneFilters:]`** (`TargetFilterEnum`):
  - `Relation`: Applies `[Relations:]` (`Enemy`, `Neutral`, `Friends`, `Faction`).
  - **[HARD] How MES rates one owner against another** (`EntityEvaluator.GetRelationBetweenIdentities`, checked at MES 49b3380).
    - **Same faction** is `Faction`. Either identity `0` (unowned) is `None`. **NPC vs player** (either direction): the *player's* reputation with the NPC's faction (`GetReputationBetweenPlayerAndFaction`). **NPC vs NPC**: the faction-to-faction reputation (`GetReputationBetweenFactions`), the same value turrets use, so `SetReputationBetweenFactions` and Torch `!faction rep change` decide MES targeting too (`third_party_integrations.md` §1H). If either NPC has no faction, the result is `Enemy`.
    - **Thresholds:** below -500 is `Enemy`, 500 and above is `Friends`, anything between is `Neutral`. 500 counts as Friends, as in vanilla (`TranslateReputationToRelationship` uses the economy's `ReputationFriendlyMin`, default 500, inclusive). The same cut-offs apply to target relations, trigger conditions (`IsAttackerFriendly` and the like), chat author colors, the shipyard discount default and the faction lists in `FactionHelper`.
    - **[HARD] Fixed in 2.75.03** (`3699674`, PR #460 for the 500 threshold; `67320b7`, PR #461 for NPC vs NPC). **Up to 2.75.02** the 500 threshold was `> 500`, so a player at exactly 500 was `Neutral` and `[Relations:Friends]` never matched. An NPC also rated another NPC from the *target owner's own* reputation with the rating faction, not the faction relation: a stored identity value, else the faction's `StartingReputation`, else Enemy at the economy's `ReputationHostileMid` (vanilla -1000). That value drifted in fights (vanilla damage reputation lowers the attacker's, unless the faction has `<StaticReputation>true</StaticReputation>`) and could differ per direction (faction A static at 500, B at -1500: B rated A's grids `Enemy`, A rated B's `Neutral`). On those builds, target the faction by name to get the faction relation.
    - **NPC vs player is still identity-based.** A player's reputation with an NPC faction can drift or be stuck: a static faction keeps its first value, its `StartingReputation`, for everyone (`StaticReputation`).
    - **[HARD] Fixed-gun line of fire and the `IsAttacker*` conditions use these rules too** (2.75.03+, `49b3380`, PR #463). `BaseWeapon` holds a fixed gun when the first grid or shield on its line is not `Enemy` (`OwnershipHelper.GetTargetReputation`), and that check now uses the faction-to-faction relation for NPC vs NPC. `IsAttackerHostile`/`IsAttackerNeutral`/`IsAttackerFriendly` call `GetRelationBetweenIdentities`, so a same-faction attacker (`Faction`) and ownerless damage such as deformation (`None`) pass none of the three. **Up to `67320b7`** both checks rated an NPC from the target owner's own reputation with the other faction: a high static `StartingReputation` read every NPC attacker as Friendly and held fixed guns on enemy NPC grids; a low one read every NPC as hostile. On those builds, use `[CheckIfDamagerIsNpc:true]` alone and let the receiving profile's target filter decide.
    - **Commands**: `[CheckRelationSenderReceiver:true]` and `[CommandCheckRelationSenderReceiver:true]` compare against the same method; from `49b3380`, a sender with owner `0` rates `None`.
    - To make an NPC faction fight another whatever the reputation, target it by name: `[MatchAllFilters:Faction]` + `[FactionTargets:<TAG>]`, or `[MatchAnyFilters:Relation]` + `[MatchAnyFilters:Faction]` to keep Enemies too. To make two NPC factions ignore each other, list each one in the other's `[MatchNoneFilters:Faction]` + `[FactionTargets:]`. From 2.75.03 setting the faction relation to Neutral or Friends does the same.
  - **[HARD] A grid with no owner counts as Enemy** (`GetRelationsFromList` returns Enemy for an empty owner list). Powered ownerless debris passes `[Relations:Enemy]` and can pull NPCs off their real target; `[MatchAllFilters:Owner]` + `[Owners:Player]` + `[Owners:NPC]` skips it.
  - `Owner`: Applies `[Owners:]` (`Unowned`, `Player`, `NPC`).
  - `Powered`: Ignores unpowered floating wrecks.
  - `OutsideOfSafezone`: Prevents wasting ammunition against safezone shields.
  - Also `Altitude`, `Broadcasting`, `Faction`, `Gravity`, `LineOfSight`, `MovementScore`, `Name`, `PlayerControlled`, `PlayerKnownLocation`, `Shielded`, `Speed`, `Static`, `TargetValue`, `Underwater`, `AirDensity`, `GravityThrust`, `IgnoreStealthDrive`.
  - **[HARD] `TargetValue`** (with `[MinTargetValue:]`/`[MaxTargetValue:]`, `-1` = no bound) and `[GetTargetBy:HighestTargetValue]` use the threat-score value summed over the target's linked grids ([`spawning_and_conditions.md`](spawning_and_conditions.md) §3C). From 2.77.01 (PR #491, `aacf239`) multi-grid targets score lower: each grid adds only its own power, not the whole group's, and size uses the local box. Recheck `[MinTargetValue:]` thresholds on docked or rotor-heavy targets after updating.
  - **[HARD] `GravityThrust` and `AirDensity` never matched before MES 2.74.05**: both recorded an `Underwater` hit instead of their own (`TargetingSystem.cs:962`, `:998`), so `[MatchAllFilters:GravityThrust]` rejected every target and `[MatchAnyFilters:Underwater]` could pass falsely.
  - `GravityThrust` (2.74.05+): passes when the target is outside gravity, or when this NPC's working **up-facing** thrusters can lift its mass in the gravity at the target's position (atmospheric thrust if air density there is ≥ 0.7, otherwise in-gravity thrust; recalculated at most every 2.5 s, `ThrustSystem.CalculateMaxGravity`). Use it to stop atmospheric craft chasing targets they cannot reach.
  - **[HARD] `AirDensity` is still inverted in 2.74.05**: it tests the **NPC's own** air density, not the target's, and the bound checks are reversed (`(Min > -1 || density >= Min) && (Max > -1 || density <= Max)`). On a planet it passes whenever `[MaxAirDensity:]` is set (any value ≥ 0) and fails whenever it is not, whatever the actual density; off-planet it passes only if both bounds are ≤ 0. Do not rely on it.
- There are no `[UsePriorities:]`, `[TargetRules:]` or `[TargetSubsystems:]` tags; MES ignores them.
- **[HARD] Forced targets are checked against the override profile, not `[TargetData:]`** (`TargetingSystem.cs:286`: `ForceTargetEntityId == 0 ? NormalData : OverrideData`). A target is forced by `[SwitchToReceivedTarget:true]` (a command's target, the damager or a turret's target), `[SwitchTargetToDamager:true]`, the Hunter behavior switching to its damager, and the saved target restored on world load (`CoreBehavior.cs:1359-1362`).
  - Set it with `[OverrideTargetData:<profile>]` in the behavior. The default is `RivalAI-GenericTargetProfile-EnemyOverride`: `[Target:Override]`, 10 km, `[MatchAllFilters:OutsideOfSafezone]`, `Owner` (Player, NPC) and `Relation` with `[Relations:Enemy]`.
  - A behavior that picks targets by faction name also needs an override profile that accepts that faction, or it drops every forced target from it: an attacker, a squadmate's target, its own target after a restart. Copy the default and replace `[MatchAllFilters:Relation]` with `[MatchAnyFilters:Relation]` + `[MatchAnyFilters:Faction]` + `[FactionTargets:<TAG>]`.
  - The reverse: the default override ignores the `[MatchNoneFilters:Faction]` skips in `[TargetData:]`, so a grid fires back at a faction it skips once that faction shoots it. To keep a faction off-limits even then (e.g. a neutral objective faction whose turrets shoot rule-breaking grids), give the override profile the same `[MatchNoneFilters:Faction]` + `[FactionTargets:]`.
  - The chosen profile is saved in the grid's behavior settings (`BehaviorSettings.OverrideTargetProfile`), so grids spawned before a change keep the old one. Test with fresh spawns.

---

## 5. Squad Command Networks & Parent-Child Logistics

RivalAI allows inter-grid communication using radio commands:

### A. Calling Reinforcements on Damage
1. **Damaged Grid (Caller)**:
   ```xml
   [RivalAI Action]
   [BroadcastCommandProfiles:true]
   [CommandProfileIds:ModPrefix-Command-RequestBackup]
   ```
2. **Command Profile**:
   ```xml
   [RivalAI Command]
   [CommandCode:CallReinforcements]
   [SingleRecipient:false]
   [SendWaypoint:true]
   [MatchSenderReceiverOwners:true]
   [Waypoint:ModPrefix-Waypoint-BackupLocation]
   ```
3. **Patrol Grid (Responder)**:
   Trigger of `[Type:CommandReceived]` with `[CommandReceiveCode:CallReinforcements]`:
   ```xml
   [RivalAI Action]
   [AddWaypointFromCommand:true]
   [ChangeBehaviorSubclass:true]
   [NewBehaviorSubclass:Fighter]
   [ChangeAutopilotProfile:true]
   [AutopilotProfile:Primary]
   ```

### B. Parent-Child Logistics (Enenra GFA Courier Pattern)
- A static station summons a dynamic courier grid (`[SingleRecipient:true]`, `[CommandCheckFromParent:true]`).
- Transmits landing coordinates via `[AddWaypointFromCommand:true]`.
- Courier approaches, reduces altitude (`NewAutopilotMinAltitude:15`), lands, resupplies stock, and retreats.
- **[HARD] "Parent" means the grid whose `[RivalAI Spawn]` profile (run from an action) spawned this NPC** (`ActionSystem.cs` sets `SpawnProfile.ParentId`, `PrefabSpawner.cs` copies it to `NpcData.ParentId`). SpawnGroup/event spawns have no parent.
- **[HARD] `CommandFromParent` was broken before MES 2.75.00 (fixed in `0900b20`, GV PR #386, 2026-10-12)**: `ParentId` stored the parent RC's **owner identity**, not its entity, and was not saved. The condition passed for a command from *any* grid with the same owner (usually every grid of that NPC faction), and after a server restart it never passed. It now compares the sender's Remote Control `EntityId` and `ParentId` is saved (`[ProtoMember(49)]`). NPCs spawned before the fix still have `ParentId = 0` after a reload and never match.

### B2. Receiver Filters for Parent/Child and Escort Commands (`[RivalAI Command]`) [HARD]
Added in `0900b20`/`531802f` (GV PR #386). All default `false`; each one that is `true` must pass (AND), checked on receipt together with `MatchSenderReceiverOwners`/`CheckRelationSenderReceiver`, before any `CommandReceived` trigger runs. A filtered-out grid is skipped completely: it does not take a `SingleRecipient` slot and is not added to `AllowUniqueCommandCodeSenderOnly` (see C).
- `[MatchReceiverParent:true]`: only the grid that spawned the sender receives it (child ➔ parent).
- `[MatchReceiverChild:true]`: only grids the sender spawned receive it (parent ➔ children).
- `[MatchReceiverEscort:true]`: only grids whose active behavior is `Escort` and that are escorting the sender receive it (leader ➔ escorts).
- `[MatchReceiverLeader:true]`: only the grid the sender is escorting receives it; the sender must be running `Escort` (escort ➔ leader).
- Leave `[MatchSenderReceiverOwners:true]` (default) on; it still applies. Prefer these over `[CommandCheckFromParent:]` on the receiver, which only gates one trigger's condition, while these stop the command at the radio.
- Requires MES 2.75.00 or later. On older builds the tags are ignored and the command goes to every receiver in range. The 2.75.00 patch notes call the first tag `MatchSenderReceiverParent`; the parsed name is `[MatchReceiverParent:]` (`CommandProfile.cs`).

### C. Command Delivery Semantics (`TriggerSystem.cs` / `CommandHelper.cs`) [HARD]
- **Synchronous delivery**: with `[CommandDelayTicks:0]` (default) `CommandHelper.SendCommand` invokes every listener immediately, inside the sender's action. A receiver's reply is therefore delivered back to the sender *before the sender's action finishes*.
- **Action ordering trap**: within one `[RivalAI Action]`, `BroadcastCommandProfiles` runs before `EnableTriggers` (`ActionSystem.cs`). An action that sends a request and enables the reply listener in the same breath misses the reply, because it arrives while the listener is still disabled. Enable the listener from an earlier action or a separate timer.
- **A grid can go deaf to commands for good (up to 2.78.00)**: a command that reaches a grid whose AI is not ready (Remote Control off, damaged or without power, no physics, not NPC-owned) removes that grid's command listener, and nothing adds it back until the behavior is set up again, such as after a world reload. One brief power cut or EMP at the wrong moment is enough. Fixed on master `ee6a749`, not released yet: such a command is skipped and the listener stays until the grid closes (`TriggerSystem.cs:595-611`).
- **`[AllowUniqueCommandCodeSenderOnly:true]` records while disabled (up to 2.78.00)**: fixed on master `ee6a749`, not released yet, which records a sender only when the trigger fires, so the deliberate use below stops working. Before it, `ProcessCommandReceiveTriggerWatcher` adds `senderEntityId + receiveCode` to `ReceivedCommandSenderCode` *before* it checks `UseTrigger` or whether the command code matches (only the command `Type` is checked first). A command that arrives while the trigger is disabled, or with a different code, still permanently blacklists that sender for that trigger (stored in the RC, survives reloads). Combined with the ordering trap above this can silently blacklist the intended replier. It can also be used on purpose: get one reply from a sender while the trigger is disabled to exclude it forever (e.g. "fly to any friendly base except the one that spawned me").
- **`[ReturnToSender:true]`** on a reply command sets `SingleRecipient` and targets the requesting Remote Control only.
- **`[SendDamagerEntityId:true]` never hands over the attacker** (every version up to master `6eab7a4`, 2026-12-22). `CommandHelper.cs:272-277` copies the last attacker only when there is none, and nothing reads the value on the receiving side: `[SwitchToReceivedTarget:true]` and `[InheritLastAttackerFromCommand:true]` read the command's target, so without one the second even clears the receiver's own last attacker. Two ways that work: `[SendTargetEntityId:true]` in the command profile sends the sender's current target; or, in the action of a `[Type:Damage]` trigger, `[BroadcastDamagerTarget:true]` + `[BroadcastSendCode:<code>]` sends the attacker (`ActionSystem.cs:579-609`), to every faction in range that listens for that code. `audit_mes_tags.ps1` warns on the dead tag.
- **`{FactionTag}` in `[CommandCode:]`** is replaced with the sender Remote Control owner's faction tag (`Command.PrepareCommand`), so one command profile can address faction-specific listeners (`[CommandReceiveCode:Request-GRAY]`). This is a separate replace from `IdsReplacer`; receive codes go through `IdsReplacer` instead.

---

## 6. Thruster Direction Requirements, FighterPlane & Rover Locomotion

RivalAI completely controls grid propulsion via direct override percentage injection (`Block.ThrustOverridePercentage`) on all registered thrusters (`ThrustSystem.cs` / `ThrusterProfile.cs`). This bypasses standard player flight inputs and creates hard directional dependencies.

### A. Thruster Directions: What Each One Is For [HARD]
MES 2.75.00 (MES PR #402) made `CalculateDirectForwardThrust` compare the **forward component** of velocity with the speed band (`ThrustSystem.cs:209, 241-256`); it used the unsigned `velocity.Length()` before. A grid moving backwards now gets forward thrust instead of "braking" with reverse thrust, so a grid missing some directions **no longer runs away backwards into space** (field-observed after the change). Six directions are no longer a hard requirement; each missing direction costs a specific ability:

| Missing | What breaks | Where |
|---|---|---|
| **Backward** (reverse) thrust | No braking. Over-speed braking (`Brake To Desired Speed`) uses the backward thrusters, so it has no force. With `[SlowDownOnWaypointApproach:true]` the stopping distance also comes from them (`:210`), so it is `0`; without that tag it is `-1` anyway (`:492`). Either way MES keeps full thrust until `WaypointTolerance`, then coasts through. It overshoots, turns around and comes back, oscillating around the waypoint (bounded on 2.75.00+). Dampeners can't brake either. | `CalculateStoppingDistance` (`:490-510`) |
| **Side** thrust | Dampeners can't stop sideways sliding in turns. `Fighter` strafing (`Strafe` mode, random X/Y/Z directions in `CalculateStrafeThrust`) drifts uncontrolled in a direction with no thrusters. | `Fighter.cs`, `ThrustSystem.cs:514+` |
| **Up / down** thrust | With level mode on (§3A), no altitude hold toward the waypoint: `CalculateHoverThrust` drives up/down thrust only. With level mode off, MES never commands them; they act only through dampeners. | `ThrustSystem.cs:70-76, 278-398` |

- Forward-only aircraft: use `FighterPlane` (§6B), which never needs to brake.
- **Before 2.75.00** the unsigned check made the missing-thruster cases far worse: past `MaxSpeed` the grid fired reverse thrust even while moving backwards and accelerated away indefinitely, and before commit `941e8c2` (jayph, also 2.75.00) stopping distance was read from the **forward** thrusters, so a forward-only grid thought it could brake. Treat six directions as required on those builds.
- **[HARD]** While MES brakes (`SetZ(true, true, 1)`), forward thrusters get `0.0001f` override, which also stops vanilla dampeners from using them (`ThrusterProfile.UpdateThrusterBlock()`).
---

### B. Single Forward Thruster Architecture (`FighterPlane`) [HARD & SOFT]
[`FighterPlane.cs`] is the sole RivalAI flight subclass engineered to operate with only forward-facing propulsion:

- **No Strafing Mode [HARD]**: `FighterPlane` never activates `NewAutoPilotMode.Strafe`. It uses only `RotateToWaypoint | ThrustForward | PlanetaryPathing | WaypointFromTarget`. All thrust is channeled through the nose.
- **Continuous Attack-Run State Machine [HARD]**: Unlike `Horsefly` or `Sniper`, it never comes to a hover stop. It runs an unbroken cycle: `ApproachTarget` -> `EngageTarget` (diving gun run) -> `Breakaway` -> `OffsetWaypoint` -> repeat.
- **Velocity-Aligned Breakaway & Climb (`keepInDirectionOfVelocity`) [HARD]**:
  - At `FighterPlaneBreakawayDistance`, it calls `CreateAndMoveToOffset(keepInDirectionOfVelocity: true)`.
  - In planetary gravity, `AutoPilotSystem.OffsetWaypointGenerator()` strips the vertical gravity component from `MyVelocity` and projects the breakaway waypoint **straight ahead along the plane's existing flight path**, elevated to `IdealPlanetAltitude` / `OffsetPlanetMinTargetAltitude`.
  - The aircraft fires fixed guns at the target during the dive, then pitches up into a climb straight through and over the target. It extends away at full speed without attempting to brake or flip 180°.
- **Planetary Recommendation (`FighterPlane` vs `Strike`) [SOFT]**: Consider testing `FighterPlane` over `Strike` for planet-only aircraft NPCs, even without aerodynamic surface mods. Standard vanilla thrust aircraft with forward-bias thrust may benefit from the velocity-aligned climbing breakaway (`keepInDirectionOfVelocity = true`), avoiding the sharp vector changes, skidding, and ground-pancaking inherent to `Strike`'s randomized offset selection.
- **Not for air-to-air [SOFT]** (GVK playtest): because the breakaway point goes straight ahead along the flight path, a `FighterPlane` chased by another aircraft keeps flying away from the fight instead of turning back in. Against air targets use `Strike` with a close, level line-up point (`aircraft_behaviors_and_tuning.md` §1, items 1 and 5).
- **Gravity Gate Limitation [HARD]**: In `AutoPilotSystem.cs`, `keepInDirectionOfVelocity` is gated by `if (InGravity())`. In space, offsets revert to random directions (`VectorHelper.RandomDirection()`). Single-thruster `FighterPlane` setups will fail in zero-G.
- **Gravity & Aerodynamics Dependency [SOFT]**: Space Engineers vanilla physics provides no aerodynamic lift. Single-thruster aircraft require sufficient pitch authority to generate vertical lift by angling forward thrust upward, or require an aerodynamics mod (e.g., Draygo's *Aerodynamic Physics*, *Plane Parts*).

---

### C. Thrust-Driven Rovers & Ground Vehicles (Best Practices & Pitfalls) [HARD & SOFT]

RivalAI does not drive `IMyMotorSuspension` wheel motors via the autopilot. Ground vehicles (`FakeRoverPathing` or standard behaviors) rely entirely on **thrusters for locomotion** and **gyroscopes for steering**. Ground rovers experience severe instability, stratospheric launches, and motion deadlocks without proper thruster architecture and specialized autopilot tuning.

#### 1. Locomotion & Thruster Architecture [HARD & SOFT]
- **No Native Wheel Propulsion [HARD]**: RivalAI has zero code driving wheel suspension propulsion or steering. Wheeled rovers need internal/hidden forward and backward thrusters and gyroscopes; side and down thrusters are strongly recommended (§6A says what each direction does).
- **Who fires the up, down and side thrusters depends on the level mode [HARD]** (§3A):
  - **Fly-level off (the template below):** MES commands only forward/backward thrust (`CalculateDirectForwardThrust`, `ThrustSystem.cs:190-261`) and climbs by pitching the nose at the waypoint. Up, down and side thrusters act only through vanilla inertia dampeners, so keep `[DisableInertiaDampeners:false]`. **[SOFT]** A wheeled rover with dampeners off never fired them and slid sideways; with dampeners on, an upward thruster floated it off bumps, so save upward thrusters turned off on light rovers and keep the down and side ones.
  - **Fly-level on:** `CalculateHoverThrust` drives up/down thrust toward the waypoint altitude (`ThrustSystem.cs:278-398`): up thrust when below it (`SetY`), down thrust to brake upward motion (`CalculateStoppingDistance` on the down thrusters). Missing thrusters in a direction leave that correction at zero.
- **Forward & Backward Thrusters [HARD]**: Forward propulsion and waypoint deceleration. Without reverse thrusters neither over-speed braking nor the `[SlowDownOnWaypointApproach:true]` slow-down has any force, so the rover blows through waypoints at full speed and has to turn back.

#### 2. The Four Ground AI Failure Modes & Deadlocks [HARD]
1. **The Scalar Reverse Runaway Trap (fixed in MES 2.75.00, MES PR #402)**:
   - Before 2.75.00, going downhill or over a bump past `MaxSpeed + MaxSpeedTolerance` made MES fire 100% reverse thrust, and because the check used the unsigned `velocity.Length()`, it kept firing once the rover rolled backwards, accelerating it backwards into the sky.
   - Since 2.75.00 the check uses the forward component of velocity (`ThrustSystem.cs:209, 250`): a rover rolling backwards gets forward thrust. A downhill overspeed now just brakes (needs reverse thrusters, §6A).
2. **The Collision Evade Point Can Be Straight Up (`AutoPilotSystem.cs:1038-1062, 1333-1420`)**:
   - **[HARD]** In gravity, velocity evasion ignores terrain (§3A). A grid, safe zone, shield or player in the velocity ray triggers it. Near the ground the Down ray hits terrain inside the 300 m evade distance, so Down is never a candidate; Up is clear, and so are the sides unless terrain rises into them. MES picks the clear point closest to the waypoint, so for a waypoint level with the NPC Up ties with each clear side.
   - **[SOFT]** (inferred, not field-tested) So a hover or thrust rover can pick an evade point 300 m up and climb toward it, then again at the next hit (a base, a safe zone, the target itself). A wheeled rover has nothing to climb with. Terrain alone never triggers it, so a rover that climbs for no visible reason was not evading terrain.
   - **Fix**: set `[UseVelocityCollisionEvasion:false]` on ground units. It doesn't stop the offset re-roll on terrain (§3A); `[MinimumSpeedForVelocityChecks:1000]` does, though on dunes that re-roll caused no visible wandering in a field test (§3A).
3. **The 180° Backflip (`RotationSystem.cs:85-125, 179-201`)**:
   - With the waypoint in the rear hemisphere, `CalculateGyroAxisRadians` turns the angle difference into 90° for **both** yaw and pitch (`totalAngle > 0` pads it to 180°, then halves it). That is past `RotationSlowdownAngle` (default 70°), so both axes ask for the full rate (`2π` small grid, `π` large grid). The direction comes from left vs right (yaw) and up vs down (pitch); a tie picks the negative direction.
   - The gyros get a diagonal command and the axis multipliers decide the mix: with pitch anywhere near yaw, the grid backflips toward the waypoint instead of turning on the ground. Yaw is not paralyzed; it saturates too.
   - **Fix**: keep the pitch multiplier far below yaw (**[SOFT]** pitch 0.05–0.1 with yaw 1.5–5 stopped it), or use `FlyLevelWithGravity`, which aims pitch at level and never at the waypoint, where its other effects are acceptable (§3A). `MaxRotationStep` and `MaxRotationMagnitude` only slow the backflip. Roll always aims at level, so keep it for self-righting and resisting flips.
4. **The Tilt Thrust Cutoff (level mode only) (`ThrustSystem.cs:70-76, 273, 409-416`)**:
   - Applies only while `LevelWithGravity` is active (`FlyLevelWithGravity:true` or `LevelWithGravityWhenIdle:true`), because only then does MES run `CalculateHoverThrust`. With both off, as in the template below, MES uses `CalculateDirectForwardThrust`, which never checks tilt, and `HoverUpAngle` does nothing. `UseSurfaceHoverThrustMode` does not change this.
   - In `CalculateHoverThrust()`, tilt from gravity above `HoverUpAngle` cuts up and forward thrust (`"Not Level With Gravity Direction"`):
     ```csharp
     _thrustToApply.SetY(false, false, 0, _orientation);
     _thrustToApply.SetZ(false, false, 0, _orientation); // Shuts off ALL forward thrust!
     ```
   - `HoverUpAngle` defaults to **`10` degrees** (`AutoPilotProfile.cs:336`). Standard SE ramps are 18.4° (3x1), 26.5° (2x1), and 45° (1x1), so a leveled ground unit stalls on them; raise `[HoverUpAngle:]` if it must use level mode.

#### 3. Slope Dynamics & The "3/4 Wheels in the Air" Conflict [HARD & SOFT]
- **The Gravity vs Terrain Normal Conflict**: `[FlyLevelWithGravity:true]` forces the rover chassis to remain perpendicular to the planet's gravity vector (`_upDirection`). On any hill or slope, the terrain normal is tilted relative to gravity. Forcing the chassis level lifts the uphill or downhill wheels into the air (balancing on 1 or 2 wheels).
- **The Solution**: Set `[FlyLevelWithGravity:false]`. This allows the suspension to sit flush on slopes naturally.
- **Remote Control Height Anchoring**: When `FlyLevelWithGravity:false`, the gyros aim the nose directly at the 3D position of the waypoint. In `CalculateHoverPath()`, the waypoint is placed at `_upDirection * IdealPlanetAltitude + stepAheadSurface`. If `IdealPlanetAltitude` is 10m or 25m, the waypoint floats in the air, causing the rover to drive with its front wheels pitched upward.
  - **Rule**: Set `[IdealPlanetAltitude]` to the **exact physical height of the Remote Control block above the ground** (typically `1.5` to `2.5` meters). This places the waypoint at bumper level, keeping pitch at ~0° parallel to terrain.

#### 4. Step Distance vs Waypoint Tolerance [CRITICAL]
- In `CalculateHoverPath()`, step-ahead waypoints are projected `HoverPathStepDistance` meters ahead.
- In `ThrustSystem.cs:442`, when `forwardDistance <= WaypointTolerance`, MES flags `"Within Waypoint Tolerance Distance"` and sets forward thrust to `0` (`SetZ(false, false, 0)`).
- **Rule**: `HoverPathStepDistance` **MUST ALWAYS BE GREATER** than `WaypointTolerance`!
  - If `HoverPathStepDistance <= WaypointTolerance` (e.g. Step 20m, Tolerance 25m), newly generated waypoints spawn inside the arrival radius, instantly zeroing forward thrust and deadlocking the rover.
  - Recommended: `[HoverPathStepDistance:50]` (use `< 100` for rough terrain) and `[WaypointTolerance:15]`.
- **Tilt margin [HARD]**: the step is taken along the 3D line to the pending waypoint, then dropped to the surface and raised to `IdealPlanetAltitude` (`AutoPilotSystem.cs:1946-1957`). When that waypoint sits high above the grid (for example an offset around an aircraft target), only `HoverPathStepDistance × cos(angle up to the waypoint)` is left between the grid and the step. At or above `IdealPlanetAltitude`, offset arrival is the plain distance to the step against `WaypointTolerance` (`:2153-2176`), so a step only just above the tolerance arrives the moment it's placed. With a zero waypoint wait, that becomes a new offset every tick, and the grid sits still re-picking offsets.
  - Keep `WaypointTolerance` at or below step × cos(the steepest angle you expect): 101/100 fails past about 8°, 111/90 holds to about 36°, 150/100 to about 48°.
  - A long step tilts small hover grids toward ground they haven't reached, so for ground units also filter out air targets (target profile `[MatchAllFilters:Altitude]` + `[MaxAltitude:]`, which is height above the surface).

#### 5. Gyro Steering & Wheel Friction [SOFT]
- **Fix the gyro ramp first (§3G).** A rover that "can't overcome wheel friction" is usually starved by Keen's gyro ramp, not short of gyros: without `[UseAircraftFlightModel:true]` + `[MaxRotationStep:0.5]` its request is far past the 0.5 rad/s gap the gyros can close per update. Cutting friction or cranking the yaw multiplier only masks this.
- **Friction trade-off**: RivalAI turns grids via gyroscopes rather than wheel steering angles, so tire friction resists the pivot but also resists sideways sliding in turns. With the step fixed, keep friction as high as still lets the rover pivot (start around 15–20%); go very low (`<= 12%`) only if it still stalls on turns. The terminal value is `FrictionNew × 100` in the prefab.

#### 6. Golden Rover Autopilot Configuration Template [REFERENCE]

Comments use `[//...]`: an XML `<!-- -->` inside `<Description>` aborts loading the mod (SKILL.md §3).

```xml
<Description>
  [RivalAI Autopilot]

  [//Ground-hugging pathing: step waypoints HoverPathStepDistance ahead at IdealPlanetAltitude above the surface (section 3A)]
  [UseSurfaceHoverThrustMode:true]

  [//Fly-level off: suspension sits flush on slopes and pitch follows the terrain. MES then drives forward/back thrust only; dampeners handle the rest]
  [FlyLevelWithGravity:false]
  [LevelWithGravityWhenIdle:false]
  [DisableInertiaDampeners:false]
  [//Set to exact physical height of Remote Control block above terrain (e.g., 1.5 to 2.5)]
  [IdealPlanetAltitude:2]
  [MinimumPlanetAltitude:1]
  [AltitudeTolerance:1]

  [//Waypoint Projection (CRITICAL: StepDistance MUST be greater than WaypointTolerance). Use StepDistance below 100 for rougher terrains]
  [HoverPathStepDistance:50]
  [WaypointTolerance:15]

  [//Gyro Authority (pitch far below yaw stops the 180-deg backflip; roll keeps self-righting)]
  [RotationMultiplierPitch:0.1]
  [RotationMultiplierYaw:1.5]
  [RotationMultiplierRoll:1.0]

  [//Gyro ramp fix (section 3G): the flight model only adds the step clamp while its other tags stay at defaults. Raise yaw toward 3 if turns stall on friction]
  [UseAircraftFlightModel:true]
  [MaxRotationStep:0.5]
  [LimitRotationSpeed:false]
  [MaxRotationMagnitude:1]

  [//Collision Evasion (Disable to stop rover evading ground voxels upward into space)]
  [UseVelocityCollisionEvasion:false]

  [//Speed & Braking Tolerances (Prevents hill bumps from tripping 100% reverse brake trap)]
  [MaxSpeedTolerance:5]
  [IdealMinSpeed:8]
  [IdealMaxSpeed:25]
</Description>
```

---

### D. Gravity Leveling & Pitch Lockout Hazards [HARD]

Setting artificial horizon leveling tags on combat craft causes total loss of pitch control, preventing grids from diving at ground targets or climbing toward waypoints:

1. **The `LevelWithGravityWhenIdle` State-Bleed Bug** (a second path: every `[ChangeAutopilotProfile]` swap runs `SetAutoPilotDataMode`, `ActionSystem.cs:1790` -> `AutoPilotSystem.cs:2370-2376`, which copies `LevelWithGravityWhenIdle` into the state and re-activates with default arguments, so the mode is also switched on by any profile swap):
   - In `AutoPilotSystem.ActivateAutoPilot()`:
     ```csharp
     if (useUserModeIdle != CheckEnum.Ignore)
         State.UseFlyLevelWithGravityIdle = (useUserModeIdle == CheckEnum.Yes);

     if (State.UseFlyLevelWithGravityIdle && Data.LevelWithGravityWhenIdle)
         CurrentMode |= NewAutoPilotMode.LevelWithGravity;
     ```
   - When an NPC spawns or loses targets, it enters `WaitingForTarget` (idle), calling `ActivateAutoPilot(..., NewAutoPilotMode.None, CheckEnum.No, CheckEnum.Yes)`. This sets `State.UseFlyLevelWithGravityIdle = true`.
   - In **`FighterPlane`** (line 192), **`Strike`** (line 192), **`Sniper`** (lines 106 & 142), and **`HorseFighter`** (line 153), the transition into `EngageTarget` calls `ActivateAutoPilot()` without passing `useUserModeIdle`, which defaults to `CheckEnum.Ignore`.
   - Because `Ignore` preserves the previous state, `State.UseFlyLevelWithGravityIdle` remains `true`. Line 889 **permanently forces `NewAutoPilotMode.LevelWithGravity` onto all subsequent combat attack runs**.

2. **The Gyro Pitch Clamping Mechanism (`RotationSystem.cs:187`)**:
   - Whenever `CurrentMode.HasFlag(NewAutoPilotMode.LevelWithGravity)` is active:
     ```csharp
     if (_upDirection != Vector3D.Zero && CurrentMode.HasFlag(NewAutoPilotMode.LevelWithGravity) && !CurrentMode.HasFlag(NewAutoPilotMode.Ram)) {
         PitchTargetAngleResult = VectorHelper.GetAngleBetweenDirections(referenceMatrix.Up, _upDirection) - VectorHelper.GetAngleBetweenDirections(referenceMatrix.Down, _upDirection);
         gyroRotation.X = (float)CalculateGyroAxisRadians(angleForwardToUp, angleBackwardToUp, PitchTargetAngleResult, gridSize, ref PitchAngleDifference);
     }
     ```
   - Pitch calculation (`gyroRotation.X`) aligns solely with gravity (`_upDirection`). **The code path calculating pitch to target/waypoint (`directionToTarget`) is completely skipped**.
   - The grid can yaw left and right towards waypoints, but its nose is permanently frozen flat against the planetary horizon. It cannot dive to fire fixed weapons, nor can it pitch up into a climb.

3. **Universal `[FlyLevelWithGravity:true]` Lockout**:
   - In the remaining subclasses (`Fighter`, `Horsefly`, `Scout`, `Hunter`, `Vulture`), moving modes pass `CheckEnum.Yes` for `useUserMode`.
   - If `[FlyLevelWithGravity:true]` is set in the profile, `LevelWithGravity` is actively commanded in all movement modes, producing the exact same pitch freeze.

4. **Golden Rule for NPC Combat Grids**:
   - For **any** craft that requires nose-pitch authority (aircraft, dive bombers, fixed-weapon gunships, snipers, attack drones):
     ```xml
     [FlyLevelWithGravity:false]
     [LevelWithGravityWhenIdle:false]
     ```
   - Reserve `LevelWithGravity` strictly for naval vessels (`Nautical`, `NauticalRoutes`), hovertanks, or broadside blimps with 100% turreted armament that never need to pitch.

5. **An idle grid is not levelled at all, so an idle ship can capsize**:
   - `ProcessRotationParallel` runs the gyro sum, levelling included, only with `RotateToWaypoint`, `RotateToTarget` or `Ram` in the mode (`RotationSystem.cs:359-369`). A `Nautical` ship with no target gets `LevelWithGravity` alone (`Nautical.cs:65`, `:87`), so MES requests no rotation and switches gyro override off (`GyroscopeProfile.cs:128-135`). `[LevelWithGravityWhenIdle:true]` and `[FlyLevelWithGravity:true]` add only that same flag, in every behavior, so neither keeps an idle grid upright.
   - **Keep it upright with the flight model's return to level (§3F), which does run while idle** [SOFT: read in source, not yet seen in game]. On every autopilot profile the ship uses:
     ```xml
     [UseAircraftFlightModel:true]
     [ReturnToLevelMultiplier:0.5]
     [ReturnToLevelSpeedCutOff:0]
     ```
     The cut-off must be 0: the default of 10 m/s turns it off on a stopped ship. It corrects roll only, from 3° up to 150° of lean, and leaves steering and thrust alone while the ship has a waypoint or target to turn to.
   - **Broadside ships**: roll is measured about `RotationDirection`, so a ship left on `Left` or `Right` corrects its pitch, not its roll. Set it back to `Forward` when the target is lost (`[Type:BehaviorTriggerD]` on `Nautical`, with `[ChangeRotationDirection:true]` + `[RotationDirection:Forward]`).

---

## 7. Waypoint Profiles & the CargoShip Waypoint Queue

### A. `[RivalAI Waypoint]` Types (`WaypointProfile.cs`, `EncounterWaypoint.cs`) [HARD]
| `[Waypoint:]` | Stored as | Behavior |
| :--- | :--- | :--- |
| `Static` / `StaticRandom` | fixed world coords | `StaticRandom` randomizes around `[Coordinates:]`. |
| `EntityOffset` | fixed world coords | `[Coordinates:]` transformed by the entity's matrix **once**, at creation. |
| `EntityRandom` | fixed world coords | Random point around the entity's position **at creation**. Use with `[RelativeEntity:Self]` for random "wander" legs. |
| `RelativeOffset` | offset, re-applied on every read | `Vector3D.Transform(Offset, Entity.WorldMatrix)` in every `GetCoords()`: the point moves and rotates with the entity. |
| `RelativeRandom` | offset, re-applied on every read | Computes a **world-space** delta (random point minus entity center) but stores it as a `RelativeOffset`, which `GetCoords()` treats as **local** and pushes through the entity's current `WorldMatrix`. The point follows the entity (with `Self` it can never be reached), and its direction/altitude are rotated by the entity's orientation. Avoid; use `EntityRandom`. Upstream: [MES #321](https://github.com/MeridiusIX/Modular-Encounters-Systems/issues/321). |

- **[HARD] Random waypoints and the Water Mod**: up to 2.77.02, `WaypointProfile.GetRandomCoords` (used by `StaticRandom`, `EntityRandom`, `RelativeRandom`) calls vanilla `planet.GetClosestSurfacePointGlobal` directly, so `[MinAltitude:]`/`[MaxAltitude:]` are measured from the **seabed**. Autopilot altitude (`PlanetEntity.SurfaceCoordsAtPosition`) *is* water-aware, and planetary pathing (`CalculateSafePlanetPathWaypoint`) lifts the pending waypoint so the grid still stays above the water. The arrival check, however, uses the raw point (see §7.B). **Fixed in 2.78.00** (`f9d3525`, PR #399): the altitude is measured from the water surface wherever water is above the ground (`WaypointProfile.cs:129-136`), and `[IgnoreWater:true]` in the `[RivalAI Waypoint]` profile keeps the old seabed measure. Without the Water Mod nothing changes.

### B. `[BehaviorName:CargoShip]` Waypoint Queue (`CargoShip.cs`) [HARD]
- The queue is `AutoPilot.State.CargoShipWaypoints`, seeded from `[CustomWaypoints:]` at init. `[AddWaypoints:true]` + `[WaypointsToAdd:<WaypointProfile>,...]` appends (duplicates allowed), `[ClearAllWaypoints:true]` invalidates everything queued, `[AddWaypointFromCommand:true]` appends a command's waypoint. Within one action they run Clear -> Add -> AddFromCommand.
- **BehaviorTrigger flags**: `A` = a queued waypoint was reached. `B` = departed a waypoint. `C` = queue went empty -> non-empty. `D` = queue went non-empty -> empty (once per transition, **including right after spawn with no `[CustomWaypoints:]`**). With an empty queue the ship heads for its auto-generated despawn coords.
- **Procedural routes**: a `[Type:BehaviorTriggerD]` trigger with `[MaxActions:-1]` whose action adds one `EntityRandom`/`Self` waypoint gives a random walk that drifts away from the spawn point; each leg is generated from wherever the previous leg ended.
- **Arrival**: `Distance(RC, waypoint) < hypot(WaypointTolerance, WaypointTolerance)` against the **raw** waypoint, not the pathing-adjusted one. If pathing holds the grid well above a low (e.g. seabed-relative) waypoint, it never arrives. Raise `[WaypointTolerance:]` or the waypoint altitude.
- **`[WaypointWaitTimeTrigger:]` defaults to 5s**, and during the wait the autopilot runs with mode `None` (no thrust). Fine for ships; aircraft brake or stall mid-air. Set `[WaypointWaitTimeTrigger:0]` on aircraft autopilot profiles that use CargoShip.

### C. Patrol Reference (`Patrol.cs`) [HARD]
- Patrol picks its waypoints around a reference point: the spawn position, unless an action set one. `[UseCurrentPositionAsPatrolReference:true]` uses the grid's position; from 2.75.03 (`94157b0`, PR #441) `[UseCommandWaypointAsPatrolReference:true]` uses the waypoint sent with a received command (`SendWaypoint`), and `[UseWaypointAsPatrolReference:true]` + `[PatrolReferenceWaypoint:<WaypointProfile>]` uses a waypoint profile. Each does nothing if the waypoint is missing or can't be calculated. `[ClearCustomPatrolReference:true]` goes back to the spawn position.
- A new reference is used from the **next** patrol waypoint: Patrol re-reads it only when it reaches a patrol point, so a grid that never arrives keeps circling the old one.
- **The re-rolls keep the old centre too [HARD].** The `WaypointAbandonTimeTrigger` timer and the collision check (`Patrol.cs`, 2.75.03) only call `OffsetWaypointGenerator(true)`, which builds the new point around `_initialWaypoint`, set when the leg began. A reference that keeps moving (a parent that flies off, re-sent every few seconds) is never followed: the grid circles where the parent was when the leg began. To keep Units with a moving parent, give the parent `[EscortOffsets:]` and hand them escort slots (§3D).

---

## 8. Trigger Timer Persistence & Cooldown Re-Roll [HARD]
- **Cooldown re-rolls on every fire**: `InitRandomTimes()` only seeds the first `CooldownTime`; `ProcessTrigger` rolls a new one from `[MinCooldownMs:]`-`[MaxCooldownMs:]` each time the trigger fires (`TriggerSystem.cs`). A 45-60 min timer varies between 45 and 60 min every cycle.
- **Timers survive save/load**: each trigger's `CooldownTime`, `LastTriggerTime` (game time), `TriggerCount` and `UseTrigger` are serialized into the Remote Control's `Storage` (`StoredSettings`) and restored on load. Progress toward a long timer carries across sessions, so a 3-hour timer still fires even if every play session is shorter than 3 hours.
- The restored snapshot replaces the trigger list built from the `.sbc`, so trigger-field edits only reach grids spawned afterwards; Action/Condition/Spawner/Command/Chat profile contents are looked up by SubtypeId at runtime and do update.
- **Grids spawned together can keep identical "random" timers [HARD code; SOFT seen].** Each `TriggerProfile` has its own `Rnd = new Random()` (`TriggerProfile.cs:341`), which .NET Framework seeds from the system tick count, so profiles created within the same few milliseconds share a seed. Only the first cooldown comes from MES's shared generator (`InitRandomTimes`, `TriggerProfile.cs:526`). Every later roll uses the trigger's own `Rnd`: after each fire (`TriggerSystem.cs:1144`), on a `[ConditionCheckResetsTimer:true]` reset (`TriggerProfile.cs:419`) and at `StartsReady:false` setup (`:1012`).
  - So two grids from one spawn can fall into step and then fire the same timer in the same tick on every cycle.
  - **Fails as:** a handshake between peers deadlocks for good. Both offer at once, both ask, neither answers (an asker doesn't grant), both time out, and it repeats.
  - **Fix:** `[Chance:]` on the action. It rolls on the shared generator (`ActionSystem.cs:60-63`), so each grid skips fires on its own. `[Chance:50]` broke the lockstep within a few rounds; shorten the timer to keep the same average rate.
- **One pass checks every trigger before any action runs [HARD]** (MES d500922). At most every 500 ms (`TriggerSystem.cs:95`), `ProcessTriggerWatchers` checks every ready trigger and its conditions; only then does `ProcessActivatedTriggers` (`:533`) run the fired triggers' actions, in list order. A boolean an action sets is first seen on the next pass, and list order can't make one trigger see another's result in the same pass. The run-time limit in [`aircraft_behaviors_and_tuning.md`](aircraft_behaviors_and_tuning.md) §1 relies on this.
  - **Fails as:** a `[Type:Session]` init and a `[StartsReady:true]` placement check (`[Type:InsideActiveZone]` + `[ForceDespawn:true]`) fire on the same first pass, so a spawn announcement in the init goes out for a grid the check removes. `ForceDespawn` only flags the grid; the cleanup task closes it a few ticks later (`Cleaning.RemoveGrid`, `Tasks/GridCleanup.cs:19`), and `ProcessTrigger` skips only a grid whose Remote Control is already gone (`TriggerSystem.cs:1118`).
  - **A `[StartsReady:false]` delay timer is not a safe fix.** Its clock starts at setup (`ResetTime`, `CoreBehavior.cs:1417`), but the first pass waits until the AI is ready (working Remote Control, physics, NPC owner; `IsAIReady`, `CoreBehavior.cs:316`), so a short delay can still land on that first pass.
  - **Fix:** give the dependent action its own trigger with `[UseTrigger:false]`, switch it on from the init (`[EnableTriggers:true]` + `[EnableTriggerNames:]`), and add a condition on the boolean the other trigger sets (for example `[CheckFalseBooleans:true]` + `[FalseBooleans:<despawned flag>]`). The check skips a disabled trigger (`TriggerSystem.cs:110`), so it is first checked on the next pass, after the other trigger's actions have run. `[MaxActions:1]` keeps it from repeating after a reload, since `TriggerCount` is stored (above).
- **`[Type:Session]` fires on every load, not once per grid [HARD].** `SessionTriggerActivated` is `[ProtoIgnore]` (`TriggerProfile.cs:246`), so with `[MaxActions:-1]` an init runs again after each server restart. That suits setup that must be redone (custom strings, counters); anything meant once per spawn needs `[MaxActions:1]` or its own trigger.

---

## 9. Despawn Triggers (`[Type:Despawn]` and `[Type:DespawnMES]`) [HARD]

`Type:Despawn` runs when the behavior itself decides to despawn. `Type:DespawnMES` runs for **every** removal MES performs, and is matched by a string, not by a flag.

- **A `DespawnMES` trigger needs `[DespawnTypeFromSpawner:]`, or it effectively never fires.** `TriggerSystem.ProcessMESDespawnTriggers` runs the trigger only if the setting is `Any` or **equals the grid's despawn source exactly**; an empty setting matches only an empty source, and only `/MES.Debug.RemoveAllNpcs` leaves the source empty. Sources MES sets: `CleanUp-BlockCount`, `CleanUp-Distance`, `CleanUp-Timer` (`Cleaning.cs`), `Despawn-Behavior` (`DespawnSystem.cs`), `Despawn-Debug` (`LoggerTools.cs`), `Cargo Ship Reached End of Path / Distance` (`CargoShipWatcher.cs`), and a caller-supplied reason or `ForceRemove` (`Cleaning.cs`). **Fails as**: a `DespawnMES` trigger written without a type never fires in normal play. Upstream: MeridiusIX/Modular-Encounters-Systems#387. `audit_mes_tags.ps1` flags it.
- **`CleanUp` and `PathEnd` work from MES 2.75.02 (`16f6a16`, PR #411).** `CleanUp` matches any `CleanUp-*` source and `PathEnd` a cargo ship reaching the end of its path. Up to 2.75.01 the function computed `despawnMatch` for them and never read it, so only `Any` or an exact source string such as `CleanUp-Distance` worked.
- **Telling admin despawns apart (technique).** `/MES.Debug.DeleteGrid` sets `Despawn-Debug`, but only on the grid you point at; its linked grids keep an empty source, and only the remote control's grid reaches the triggers (`LoggerTools.cs` `DeleteGrid`, `Cleaning.RemoveGrid`, `NpcManager.RegisterDespawnWatcher`). `/MES.Debug.RemoveAllNpcs` sets no source. A grid whose `Npc` data is null also arrives with an empty source, because every source setter checks `Npc != null`. No condition or token can read the source, so to treat admin removals differently, put a `[DespawnTypeFromSpawner:Despawn-Debug]` trigger and a `[DespawnTypeFromSpawner:]` trigger (written empty, on purpose) **above** the `Any` trigger. Give them an action that sets a stored bool, and have the `Any` path check that bool. This works because `ProcessMESDespawnTriggers` walks the triggers in list order and runs each match's actions, including `ManuallyActivatedTrigger*` chains, before it checks the next trigger. A behavior's list order is its `[Triggers:]` and `[TriggerGroups:]` lines in order, and the first copy of a SubtypeId wins (`TriggerSystem.InitTags`, `AddTrigger`). `audit_mes_tags.ps1` accepts the explicit empty tag.
- **`DeleteGrid` fires the triggers even when it can't remove the grid.** `GridCleanup` runs the `DespawnMES` actions before its ownership check, and that check stops the close for a grid with non-NPC owners unless `ForceRemove` is set.
- **A behavior's own despawn reaches `DespawnMES` too.** `DespawnSystem.cs` runs the `Type:Despawn` triggers, then `DespawnGrid()` flags the grid with source `Despawn-Behavior`, and `Tasks/GridCleanup.cs` invokes the `DespawnMES` actions. **Technique**: one `[Type:DespawnMES]` + `[DespawnTypeFromSpawner:Any]` trigger covers every removal; a separate `Type:Despawn` trigger with the same actions runs them twice on a behavior despawn.
- **`DespawnMES` actions run just before the grid closes.** `GridCleanup` invokes them and queues `cubeGrid.Close()` on the game thread straight after. **Fails as**: a command with `[CommandDelayTicks:]` above `0` is dropped, because by the time it is delivered the sender's Remote Control is closed. The null check in `TriggerSystem.cs` does not catch it (the closed entity's position component is not null); the command fails the range check instead, since the closed sender no longer reports its real position **[SOFT: mechanism from a test run's trace; the drop itself is HARD]**. Send commands from despawn actions with no delay.

