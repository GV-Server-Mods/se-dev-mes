# Aircraft Attack Runs, Triggers, Weapons & Tuning

Companion to `behaviors_and_autopilot.md` for anything that flies (propeller aircraft and hover fighters). That file already covers the subclass list, the
`FighterPlane` breakaway (section 6B), the thruster-direction requirements (6A) and the `LevelWithGravity` pitch lockout (section 3A and 6D). This file adds what
is not there yet: how the attack-run cycle is tuned, which triggers swap profiles, the gates and ammo rules for fixed guns, **why WeaponCore fixed guns never fire from MES**, and a tuning method.

**Verified against**: MES 2.74.00 and CoreSystems (WeaponCore) 3.0 source, plus in-game testing of forward-thrust propeller aircraft. Hover/omni-thrust statements are read from source and
were **not** flight-tested unless stated. **[HARD]** = read in source (file:line given) or seen in a real log/prefab. **[SOFT]** = inferred or measured in play.

---

## 1. The attack-run cycle (`Strike` / `FighterPlane`) **[HARD]**

States: `WaitingForTarget` -> `ApproachTarget` -> `EngageTarget` -> back to `ApproachTarget` after the breakaway. `FighterPlane` is `Strike` line for line except the breakaway offset keeps the
plane's velocity direction (`FighterPlane.cs:256`); both read their distances from the **autopilot profile** whenever one is attached (`Strike.cs:22-25`), so the behavior-level
`[StrikeBegin...]` / `[FighterPlaneBegin...]` tags do nothing in practice. `Fighter` is the reverse: `[FighterEngageDistancePlanet:]` wins when set above 0 (`Fighter.cs:20`).

1. **Approach.** The autopilot flies to an **offset waypoint** around the target: `OffsetPlanetMinDistFromTarget` / `OffsetPlanetMaxDistFromTarget` away and
   `OffsetPlanetMinTargetAltitude` / `MaxTargetAltitude` above **the target's own position**, not the terrain (`OffsetSpace*` in space). Recalculated every `OffsetRecalculationTime` s (default 30).
   Which side of the target the offset lands on is random unless `OffsetMaxAngleFromTarget` limits it; that tag has caveats (`behaviors_and_autopilot.md` section 3E).
   Terrain floor: if that point would sit less than `MinimumPlanetAltitude` above the surface, MES moves it to `max(offset altitude, the midpoint of MinimumPlanetAltitude and IdealPlanetAltitude)` above the surface (`MathTools.ValueBetween` returns the midpoint, not a random value)
   (`AutoPilotSystem.cs:1597-1617`, MES 5fd61d1; the offset matrix is the target entity's world matrix, `:1531`). So against ground targets the line-up height is set by those two altitudes, and against air targets by the offset.
   The point follows the target: every update re-reads the target's world position (`OffsetWaypointGenerator`, only its translation is used), while the direction stays fixed until the next pick (MES `49b3380`). A point on the far side of a fleeing target moves away at the target's speed, so the plane may never get within `AttackRunDistancePlanet` of it; only `AttackRunOverrideWithDistanceAndTimer` and `OffsetRecalculationTime` end that chase.
2. **Run start.** The run begins when the plane is within `AttackRunDistancePlanet` of the **offset waypoint** (not of the target) **and** the target is farther than
   `AttackRunBreakawayDistance`. With `AttackRunOverrideWithDistanceAndTimer:true` it is also forced when the plane stays within `AttackRunOverrideDistance` of the offset waypoint for
   `AttackRunOverrideTimerTrigger` s (stops a plane circling the offset forever). `AttackRunDistancePlanet` should exceed the turn radius (`speed / rotation rate`) or the plane can orbit the offset without
   getting inside. **[SOFT]**
3. **Run.** The waypoint becomes the target. `AttackRunUseSafePlanetPathing` keeps the terrain climb active; `AttackRunUseCollisionEvasionPlanet` (default false) leaves collision evasion off because the target itself would count as the obstacle.
4. **Run end.** The run ends when the distance to the target is `<= AttackRunBreakawayDistance` (default 450) or on `BehaviorActionA` (table below). Then the next offset is picked. `Strike` raises `BehaviorTriggerB` when a run starts (`Strike.cs:194`) and `BehaviorTriggerA` when it ends (`:257`).
   **[HARD] Run time limit: `[AttackRunMaxTimeTrigger:<int seconds>]`** (autopilot profile, MES master since PR #482, `201418b`; not in a release yet). A run that lasts longer than that many whole seconds ends like a breakaway: back to approach, a new offset, `BehaviorTriggerA` (`Strike.cs:239-258`, `FighterPlane.cs:239-258`). The timer restarts at each run start (`:191`), so every run gets the full time. Default -1, and any value of 0 or less, is off. A profile swapped in mid-run applies its own limit to the run already under way, timed from that run's start.
   **2.77.00 and earlier ignore the tag:** `AutoPilotProfile.cs` has no parser for it, so it stays -1 (off) and `audit_unknown_tags.py` flags it against those builds; use the trigger limit below.
   **[SOFT] Against an aircraft a run can last forever.** Two planes on runs at each other at the same speed never get inside the breakaway distance, so neither run ends; with `[LimitPitchTurning:true]` they circled and climbed past 7 km (MES d500922). `[AttackRunMaxTimeTrigger:]` (MES master) or the trigger limit below ends them.
   **Run time limit from triggers, for 2.77.00 and earlier** (**[HARD]** code; **[SOFT]** flown, field result below). On a build that parses `[AttackRunMaxTimeTrigger:]`, that one tag replaces this whole chain:
   - A `[Type:BehaviorTriggerB]` trigger sets a boolean and restarts a Timer trigger with `[ResetCooldownTimeOfTriggers:true]` + `[ResetTriggerCooldownNames:]`.
   - The Timer trigger has `[StartsReady:false]` and the limit as its cooldown. Its conditions need the boolean and `[BehaviorModeCheck:true]` + `[CurrentBehaviorMode:EngageTarget]`. Its action sets `[BehaviorSpecificEventA:true]` and clears the boolean.
   - A `[Type:BehaviorTriggerA]` trigger clears the boolean too, as does any action that changes the subclass (a restart abandons the run without `BehaviorTriggerA`).
   - Why the boolean: MES checks every trigger (`ProcessTriggerWatchers`) before it runs any trigger's actions (`ProcessActivatedTriggers`), so without it the Timer can fire in the tick the run starts, before the reset lands. Why `StartsReady:false`: a trigger with `StartsReady:true` skips its cooldown until it first fires (`TriggerProfile.cs:397`), and the reset only moves `LastTriggerTime`.
   **Swapping a profile by altitude** (**[HARD]** code; **[SOFT]** flown, field result below):
   - `[OverwriteAutopilotProfile:true]` only replaces the slot's profile object (`AutoPilotSystem.AssignAutoPilotDataMode`), so a swap in the middle of a run keeps the run going with the new values.
   - To change one setting with height (for example `[LimitPitchTurning:false]` up high), load a copy of the profile from two Timer triggers with `[AltitudeCheck:true]`, a gap between their two heights, and a boolean for which copy is loaded. `MinAltitude`/`MaxAltitude` are above the surface, compared with a strict `>`/`<`, and the check fails off-planet (`ConditionProfile.cs:1204`).
   - MES runs the actions of every fired trigger in the order the triggers were added (`ProcessActivatedTriggers`, trigger-group list order), so when two triggers write one slot in the same tick the later one wins. List the altitude swaps before the triggers that load profiles for other reasons, and have those clear the boolean.
   **[SOFT] Field result, NPC against NPC** (MES d500922; suggested values, tune per server): three changes together kept the dogfight under about 1 km, with varied dives and climbs. They were a 10 s run limit, line-up points 50-200 m below the target, and `LimitPitchTurning` off above 1000 m (back on under 900 m). Short of all three, the fight still climbed:
   - With only the run limit, the endless spiral was gone but the pair slowly drifted up.
   - Line-up points 150-300 m below the target slowed the drift but didn't stop it, and they sometimes flew planes into the ground.
   - A `[MaxAltitude:]` gate on the trigger that starts a break turn did nothing for the climb (see the LimitPitchTurning entry in `behaviors_and_autopilot.md`).
5. **Distances that must agree.**
   - Offset distance = turn-around space. A longer offset gives a longer straight approach to line up, and a shallower dive (`atan(offset altitude / offset distance)`), which matters for targets on the ground.
   - The plane has to stay inside the target's acquisition range: compare the offset distance (plus turn-around overshoot) with the targeting profile's `MaxDistance` / `NonBroadcastVisualRange` and any `TargetFar` trigger distance (section 2).
   - The breakaway distance must leave room to pull out. Pull-out radius is about `speed / rotation rate`; a dive at angle `a` loses about `R * (1 - cos a)` plus gyro spin-up. **[SOFT]**
   - The gun firing window is roughly `MaxStaticWeaponRange - AttackRunBreakawayDistance` (section 3).
   - **Line up before the guns reach.** **[SOFT]** (GVK playtest) Put the offset distance at least 800 m beyond the fixed guns' max target distance, so the plane is lined up and on a straight approach before the target is in range, and widen the target profile's `MaxDistance` / `MaxExistingTargetDistance` and any `TargetNear`/`TargetFar` distances to cover the offset plus the turn-around (about 1 km), or the target is dropped between passes.
   - **Air-to-air: keep line-ups level or slightly low, and the floor low.** **[HARD]** mechanism (`AutoPilotSystem.cs:1610-1628`, MES `49b3380`); **[SOFT]** values (GVK playtest).
     Two NPC aircraft that target each other line up relative to each other's height, so any upward lean compounds: the plane that lines up above pulls its target up after it, and the target's next line-ups start from there. The terrain floor only ever raises a point: against a target flying under `MinimumPlanetAltitude`, every line-up goes to the Minimum/Ideal midpoint, and nothing moves one down. An upward offset (a run lined up hundreds of metres above the target) or a high floor sends a dogfight upward until it ends in space.
     - Keep the target-relative offset altitude small on every aircraft profile. On a profile that fights aircraft, lean it slightly low, for example -100 to +50, so line-ups average a little below the target and cancel the floor's push.
     - Give that profile a low floor and ideal (for example 75-150 m and 200-300 m): their midpoint is where every line-up against a low aircraft goes. Leave room to dive.
     - To fly higher over ground targets, raise the floor only on the attack-run profile, and swap a low, level dogfight profile in against aircraft (section 2).
     - An aircraft with an even offset (-100 to +100) and its own altitude band seldom climbs: the floor lifts its line-ups only into that band. **[SOFT]** (inferred, not seen) Two of them fighting well above their floors can still drift up slowly, since nothing pulls them back down.
   - The offset has to be reachable before it expires: `OffsetRecalculationTime` must exceed the flight time to the offset (`offset distance / speed`, plus the turn after a breakaway), or the plane chases a new offset every cycle and never starts a run. **[SOFT]**

**Speed during a run ([HARD] change in MES 2.75.00).** This only matters with `[SlowDownOnWaypointApproach:true]`; the default is `false`, and then `CalculateStoppingDistance` returns `-1` and nothing below applies. With it on, `CalculateDirectForwardThrust` (the straight forward-thrust path a `FighterPlane` uses; a grid in gravity with a level-with-gravity profile uses the separate hover path instead) cuts forward thrust once `CalculateStoppingDistance(...)` reaches the waypoint distance (`ThrustSystem.cs:210`).
- **Up to MES 2.74.05** it passed `Direction.Forward`, so the estimate summed the **forward** thrusters (`ThrusterProfile.GetEffectiveThrust`), the same ones driven for forward thrust. On an aircraft with only forward propellers that gave a non-zero estimate, thrust was cut inside it and the plane **coasted** (it never braked down to `IdealMinSpeed`, and in a dive gravity added speed). Flight tests on forward-propeller aircraft matched this.
- **From commit `941e8c2` (2.75.00, jayph)** it passes `Direction.Backward`: braking is measured with the reverse thrusters, as `behaviors_and_autopilot.md` section 6A item 2 always described. With no reverse thrusters `accel <= 0` and the estimate is `0`, so thrust is no longer cut by the slow-down; the plane keeps its throttle through a run. Reverse thrusters present: no change.
- **Dive caveat [HARD code, not flown]**: `CalculateStoppingDistance` still adds a gravity term to the acceleration (`dot(gravity, travelDir)`, `ThrustSystem.cs:503`), and `MathTools.StoppingDistance` uses `Math.Abs` on it, so gravity speeding the plane up in a dive is treated as braking. A forward-only plane in a dive therefore gets a non-zero estimate and can still lose thrust inside it once its speed is at or above `IdealMinSpeed`. In level flight the term is `0`, and in a climb the acceleration is negative, so the estimate is `0` and thrust is held. Expect the largest difference from 2.74.05 in level and climbing approaches, and the smallest in steep gun dives.
- Over-speed braking (`Brake To Desired Speed`) already used the reverse thrusters, so a forward-only plane still cannot brake in either build.
- Check which case applies with `/MES.IGGB` (AutoPilot section, `Forward Thrust Mode`, which shows the `Current Dist / Stop Dist` line). `/MES.BehaviorDebug.Thrust` logs only thruster removal: the thrust-mode log lines are commented out in `ThrustSystem.cs`. Where you want thrust held through a run on any build, set `SlowDownOnWaypointApproach:false`.

**`MaxVelocityAngleForSpeedControl`: 180 on MES 2.75.00+, 90 before ([HARD], `ThrustSystem.cs:207-256`, MES `bc71965`).** In `CalculateDirectForwardThrust` it decides whether speed control runs at all:
- **Velocity more than this many degrees off the waypoint direction:** full forward thrust, ignoring `IdealMaxSpeed`, any speed override and braking.
- **Within it:** speed control on the **forward component** of the velocity (`forwardVelocityAmt = dot(velocity, forward)`, MES 2.75.00, PR #402). Above `MaxSpeed + MaxSpeedTolerance` it brakes (`Brake To Desired Speed`, reverse thrusters); below `MaxSpeed - MaxSpeedTolerance` it thrusts forward. A grid moving backwards has a negative forward speed, so it gets forward thrust.
- **Too low (the default 5°)** and a moving waypoint (an escort slot, an offset recalculated mid-flight) is almost never within the angle, so the grid flies at full thrust past it, turns, and overshoots again. MES's escort speed matching (`Escort.cs` sets `MaxSpeedOverride`) and `MaxSpeedTolerance` do nothing in that state.
- **MES 2.75.00 and later: use 180.** Outside the angle MES applies full forward thrust whatever the speed, which has no use once the brake is direction-aware. At 180 the angle check never passes, so speed control always runs and the only full-thrust case left is a grid at rest (`velocity.Length() <= 0.1`). A grid moving away from its waypoint with its nose on it has a negative forward speed and gets forward thrust from speed control (`Thrust To Desired Speed`), so it still stops and turns back. **[SOFT]** Flight-tested on GVK (aircraft and escorts flew well at 180; the earlier cap to 89 was only to dodge the pre-2.75.00 reverse-thrust runaway).
- **Before 2.75.00: keep it at 90 or less.** The brake compared `velocity.Length()`, an unsigned speed, so above 90 a grid facing its waypoint while drifting away faster than `MaxSpeed` "braked" by firing reverse thrusters, pushing itself further away and gaining speed (field-observed: an escort 8 km from its slot at 150 m/s, velocity angle 179.6°, IGGB showing `Brake To Desired Speed`). The hover path (`CalculateHoverThrust`) always used the forward component and was not affected.

**After the run: a near-vertical climb [HARD code; SOFT seen].**
- With `[AttackRunUseSafePlanetPathing:false]` the run ignores `MinimumPlanetAltitude`, so a run at a ground target often ends below it.
- On the next waypoint, planet pathing sees the grid under `MinimumPlanetAltitude` above the highest terrain on its path. It flies to a climb point 50 m ahead at `IdealPlanetAltitude` above that terrain (`GetCoordsAboveHighestTerrain`, `AutoPilotSystem.cs:2063`) until it is within `AltitudeTolerance` of `IdealPlanetAltitude` (`CalculateSafePlanetPathWaypoint`, `:1796`). It looks like a straight climb over the target.
- **Fix, terrain floor only:** on the combat profile set `MinimumPlanetAltitude` below the height a run normally ends at. The run itself always aims at the target or its lead point (`WaypointFromTarget`, `:549-555`); change the dive angle with the line-up altitude (`OffsetPlanetMin/MaxTargetAltitude`).
- **Fix, a real floor between runs [HARD code; SOFT flight-tested]:** set `IdealPlanetAltitude` just above the floor and `AltitudeTolerance` to the gap, so the climb ends at the floor as a short pull-up (suggested: floor 120, ideal 150, tolerance 30). It also turns a climb over high terrain ahead (the path check reaches `MaxPlanetPathCheckDistance`, default 1000 m) into a short hop. `IdealPlanetAltitude` also sets where a line-up point under the floor is moved, halfway between the floor and it (`OffsetWaypointGenerator`), so set the line-up height with `OffsetPlanetMin/MaxTargetAltitude`, above the floor.

### Autopilot tags that do little or nothing for aircraft **[HARD]**
Checked against MES `bc71965` (upstream master).

| Tag | What the code does |
| :--- | :--- |
| `UseRotationBoostUp`, `RotationBoostUpAmount` | Parsed (`AutoPilotProfile.cs:690-699`) but never read. No effect. |
| `DesiredAngleToTarget` | No parser; always 0. |
| `MinAngleForLeveledDescent`, `MaxAngleForLeveledAscent` | Only in `CalculateHoverThrust` (`ThrustSystem.cs:355-372`); planes on direct forward thrust never use them. |
| `TryToLevelWithTarget` | Only for a static target below ground within 1200 m (`AutoPilotSystem.cs:1115`). |
| `BehaviorActionA` / `B` | `[BehaviorSpecificEventA:true]` sets A; `FighterPlane` and `Strike` end the run on it, and `Hunter` and `Nautical` read it too. `Strike` reads it only during a run (`Strike.cs:252`): set while the plane lines up, it stays set and ends the next run one behavior tick after it starts, so gate the action on `[CurrentBehaviorMode:EngageTarget]`. `BehaviorSpecificEventB` to `H` have no parser (only A is in `ActionReferenceProfile.cs:1211`), so the forced run start (B, `Strike.cs`/`FighterPlane.cs:181`) can't be set from SBC. To give a `Strike` plane a new line-up point, switch the subclass away and back in one trigger (two `[Actions:]`, each `[ChangeBehaviorSubclass:true]`, run in order): a changed subclass restarts in Init, which picks a new offset. **[HARD]** code, not yet flown. |
| `UseCollisionLeadPrediction` | Aims at a collision course (no projectile travel time) and is checked before `UseProjectileLeadPrediction`, so it replaces gun leading (`AutoPilotSystem.cs:1277`). For rams, not guns. |
| `ReverseOffsetDistAltAboveHeight` + `ReverseOffsetHeight` | When the target is more than `ReverseOffsetHeight` above the surface, the offset distance and altitude ranges swap (`AutoPilotSystem.cs:1495-1511`): the line-up point goes offset-distance **above** the target. That is the upward cascade in item 5 above; avoid it for air-to-air. |

Tags that do work and are easy to miss:
- **`[UseAircraftFlightModel:true]` (MES 2.75.00 / PR #390)**: Native atmospheric flight physics rules for gyro-steered aircraft. Enables `MaxAngleFromVelocity` (stops flat sideways sliding/drifting, e.g. `25`), `RollIntoTurnsMultiplier` (banks naturally into turns in gravity, e.g. `0.8`), `MaxBankAngle` (caps bank degrees, e.g. `45`), `ReturnToLevelMultiplier` (auto-levels wings when idle above `ReturnToLevelSpeedCutOff`), and `MaxRotationStep` (suggested `0.5`; lets the gyros push at full strength through Keen's override ramp, and builds turn and bank rate fastest: `behaviors_and_autopilot.md` §3G). See `behaviors_and_autopilot.md` §3F.
- **`[Unused:]` (default true) breaks off an attack run** when a velocity collision is predicted within `CollisionTimeTrigger` (5 s, set in `SetDefaultTags`) (`FighterPlane.cs:252, 329`; `Strike.cs` the same). At 130 m/s that is about 650 m, so a run near terrain or close to the target can end before `AttackRunBreakawayDistance`. The ray stops at any grid except the NPC's own construct, the target included (`CollisionResult.TargetIntersectionCheck`, MES `49b3380`), so a run flown straight at the target ends about 5 s of flight out, and a shorter `AttackRunBreakawayDistance` only applies to passes that aren't on a collision course (most noticeable air-to-air). `[Unused:false]` on the autopilot profile removes the check, at the risk of ramming.
- **`UseForcedRotationDampening` + `ForcedRotationDampeningAmount` (default off, 0.15):** after each gyro update MES cuts the grid's existing spin by the amount, directly through `Physics.SetSpeeds` (`RotationSystem.cs:47-80`). Less overshoot and wobble, slower turns. **[SOFT]** not flight-tested.
- **`RotationSlowdownAngle` (default 70):** above this error the gyro runs at full rate; below it the rate is the error in radians (`RotationSystem.cs:118`). It changes big turns only; small-angle wobble is already in the proportional range.
- **`MaxPlanetPathCheckDistance` (default 1000 m):** how far ahead planetary pathing scans terrain (`AutoPilotSystem.cs:2068`). At 130 m/s that is under 8 s of warning. The approach always uses planetary pathing; the run only with `AttackRunUseSafePlanetPathing:true`.
- **In gravity, a predicted terrain hit does not trigger collision evasion.** Voxel evasion runs only out of gravity; in gravity the only voxel case is the "fall" evade while moving within 15° of straight up (despite its name, it fires on climbs, not falls) (`AutoPilotSystem.cs:1037-1058`). Planetary pathing is what keeps planes off the ground.

---

## 2. Switching subclasses and profiles with triggers **[HARD]**

A common layout: a `Patrol` grid swaps to a combat subclass when a target appears, and back again.

| Trigger `[Type:]` | Fires when | Notes |
| :--- | :--- | :--- |
| `TargetNear` | a target exists and is closer than `[TargetDistance:]` (`TriggerChecks.cs:41`) | "Start combat". Before MES `bc71965` it also fired with no target when `AllowTargetFarWithoutTarget` was true (bug below). |
| `TargetFar` | a target exists and is **farther** than `[TargetDistance:]`, or there is no target and `[AllowTargetFarWithoutTarget:true]` (`TriggerChecks.cs:48`) | Before `bc71965` it **needed a live target** and never fired once the target was dead or lost. |
| `LostTarget` | the targeting system flagged the target lost (`TriggerChecks.cs:133`) | Edge, lasts one trigger pass; before `bc71965` only the first `LostTarget` trigger saw it (below). |
| `BehaviorTriggerA` / `B` | raised by the subclass: Patrol arrive / leave waypoint; Fighter engage / disengage; Strike & FighterPlane breakaway (A) / run start (B) | Use to swap autopilot profiles between phases. |

- **`[AutopilotProfile:]` takes a slot, not a profile name.** In an action it is an `AutoPilotDataMode` enum: `Primary`, `Secondary`, `Tertiary` (`ActionReferenceProfile.cs:264`, `AutoPilotSystem.cs:25`).
  The profiles behind the slots are named on the behavior profile: `[AutopilotData:<Id>]`, `[SecondaryAutopilotData:<Id>]`, `[TertiaryAutopilotData:<Id>]` (`AutoPilotSystem.cs:401/421/441`).
- **Every profile swap re-activates the autopilot from the new profile's tags** (`ActionSystem.cs:1790` -> `SetAutoPilotDataMode`, `AutoPilotSystem.cs:2370-2376`), copying `FlyLevelWithGravity` **and** `LevelWithGravityWhenIdle` into the state.
  This is a second way the pitch lockout in section 6D of `behaviors_and_autopilot.md` gets switched on, in addition to the engage activation that passes no `CheckEnum` arguments (`FighterPlane.cs:192`): with `LevelWithGravityWhenIdle:true` the mode is on after every swap.
  Keep both tags `false` in every profile of a wing-lift aircraft.
- **[HARD] `[AllowTargetFarWithoutTarget:]` was read by the wrong check from 2.1.22 until MES 2.75.02 (`bc71965`, PR #410).** Only `CheckTargetNear` read it, so `TargetFar` always required `HasTarget()` and a `TargetNear` trigger with the tag fired with no target. **Fails as** (older builds): the plane stays in its combat subclass forever after its target despawns; FighterPlane sits motionless in `WaitingForTarget`. From `bc71965`, `TargetFar` + `[AllowTargetFarWithoutTarget:true]` fires when the target is lost or destroyed, as the wiki says. Check the MES version on the server before relying on it.
- **[HARD] Target edges reach every trigger from MES 2.75.02 (`d6e5e43`, PR #405).** `CheckAcquiredTarget`, `CheckLostTarget`, `CheckSwitchedTarget` and `CheckChangedTarget` now only read their flag; the trigger pass clears all of them at its end (`TriggerSystem.cs`), as it does for `BehaviorTrigger*`. **Before `d6e5e43`** each check cleared its flag, so in one pass only the first such trigger in list order (`[Triggers:]` then `[TriggerGroups:]`) that was off cooldown saw the edge. **Fails as** (older builds): a "lost contact" chatter trigger in an earlier trigger group swallows the loss, and the patrol-return trigger never fires (intermittent: only while the chatter is off cooldown). An edge during a trigger's cooldown is still dropped on every build (`dialogue_and_chat.md`, target-state edges).
- **Reliable "back to patrol" on any build**: a `[Type:Timer]` trigger (a few seconds' cooldown) with a condition `[NoTarget:true]` that activates the switch-to-patrol trigger. It is a state check, so it can't miss an edge. While the grid is already patrolling, a disabled switch-to-patrol `Manual` trigger makes it a no-op (`ProcessManualTrigger` skips triggers with `UseTrigger:false`). Keep `TargetFar` for "target still alive but out of range".
- **Hysteresis**: make the "back to patrol" distance clearly larger than the "start combat" distance so a plane at the boundary does not flip.
- **Mark a mid-combat swap with the subclass, not a boolean.** `[BehaviorSubclassCheck:true]` + `[BehaviorSubclass:<name>]` checks the current subclass (`ConditionProfile.cs`, `ActiveBehavior.SubClass`). Use it as the "already switched" check for a swap made during combat, for example FighterPlane to Strike with a close dogfight profile when `[TargetAltitudeCheck:true]` + `[MinTargetAltitude:]` says the target is in the air. If another trigger changes the subclass (the target dies, the grid goes back to Patrol and into combat again before the next check), a boolean stays set and the swap never fires again. **[SOFT]** (GVK playtest: ground to air to ground switched cleanly.)
- `[EnableTriggerNames:]` does **not** reset a trigger's cooldown or count; only `[ResetTriggerCooldownNames:]` / `ToggledProfileResetsCooldown` do (`TriggerSystem.cs`). A `StartsReady:true` trigger skips its first cooldown (`TriggerProfile.cs:397`).

---

## 3. Weapons on aircraft

### A. MES's gates for fixed (static) guns **[HARD]**
`[RivalAI Weapons]` (`WeaponSystemReference.cs`). A fixed gun fires only when **all** hold (`BaseWeapon.cs`, `StaticDistanceAndAngleCheck`):

- the target (or waypoint) is within `MaxStaticWeaponRange`,
- the angle between the gun's forward axis and the target is `<= WeaponMaxAngleFromTarget` degrees (**default 6**),
- the point the gun's line reaches at target range is within `WeaponMaxBaseDistanceTarget` meters of the target (**default 20 m**, `WeaponSystemReference.cs:55-56`; 20 m at 1000 m range is about 1.1 deg, so with the default this is the tighter gate at almost any range; raise it together with the angle),
- no terrain or friendly grid is in the way.

`UseAmmoReplenish` (default true) gives an empty NPC gun `AmmoReplenishClipAmount` (default 15) magazines, up to `MaxAmmoReplenishments` times (**default 10**; `WeaponSystemReference.cs:61-63`, `CoreWeapon.cs:243`).
Leaving `MaxAmmoReplenishments` out does **not** make it unlimited, and MES has no infinite-ammo option.

### B. WeaponCore fixed guns must not be in "Auto (AI Controlled)" **[HARD]**
The usual reason "MES aims at the target but the WeaponCore guns never fire".

- MES fires a WC fixed gun with `ToggleWeaponFire(block, true, false, id)` (`CoreWeapon.cs:443`), which becomes `RequestShootSync(0, On, Signals.On)` (CoreSystems `ApiBackend.cs:1151`).
- WeaponCore only honors an "On" trigger when the weapon's shoot mode is **not** `AiShoot` (or the signal is `Manual`): `onConfirmed = Trigger == On && (ShootMode != AiShoot || Signal == Manual)` (`SessionUpdate.cs:576`).
- `AiShoot` is the default (`ProtoWeapon.cs:616`), shown as "Auto (AI Controlled)". A fixed gun (`TrackTargets:false`, `TurretAttached:false`) cannot fire itself in that mode, so MES's command is dropped.
- Setting the block to **Mouse Control** fixes it (confirmed in game). `KeyToggle` / `KeyFire` also pass the code check but were not tested. **[SOFT]**
- MES has no code to set the mode and the WC API has no setter, so either **save it in the prefab/blueprint** (no code) or have a mod set it at spawn through WeaponCore's terminal property `WC_Shoot Mode` (`se-dev-weaponcore` `references/quirks/terminal-api-history.md`). WeaponCore stores it as protobuf in the block's `ModStorageComponent` (key `75bbb4f5-4fb9-4230-beef-bb79c9811501`).
  `scripts/wc_shootmode.py` lists and sets it in `.sbc` prefabs, and its `classify` command tells fixed guns from turrets (turrets track and fire themselves; leave them on Auto).
- MES ignores WeaponCore's `AimLeadingPrediction`; it leads targets itself with the autopilot tags `UseProjectileLeadPrediction` (default true) / `UseCollisionLeadPrediction` (`AutoPilotSystem.cs:1275-1290`).

---

## 4. Hover / omni-thrust fighters **[SOFT]** (source-read, not flight-tested)

- `Fighter` approaches with `RotateToWaypoint | ThrustForward | PlanetaryPathing | WaypointFromTarget`, then **engages with `RotateToWaypoint | Strafe | WaypointFromTarget` and no `ThrustForward`**: it strafes with lateral/up/down thrusters and needs `[AllowStrafing:true]` (`Fighter.cs`). Strafing needs thrusters on every side it strafes toward (`behaviors_and_autopilot.md` §6A).
- For hover craft, `LevelWithGravity` is the intended mode rather than a bug: in gravity with `ThrustForward` it swaps `CalculateDirectForwardThrust` for `CalculateHoverThrust` (`ThrustSystem.cs:70`), which holds altitude against the waypoint
  (`AltitudeTolerance`, `MaxVerticalSpeed`, `HoverUpAngle`). The price is the pitch lockout: the nose stays level, so a leveled hover craft will not nose-dive at targets. `UseSurfaceHoverThrustMode` is a separate pathing switch, not this routine (`behaviors_and_autopilot.md` §3A).
- If a hover fighter must aim its nose up or down at targets, run it without `LevelWithGravity` and give it enough vertical thrust to hold altitude on its own.

---

## 5. Tuning method (what worked)

1. **Change one thing at a time and test it.** A rewrite that changed six numbers at once made every plane crash and identified nothing. Keep numbered copies of the behavior files and install one at a time.
2. **Watch the flight path, not just the nose.** Fly the NPC variant in steady flight and see how far its path actually follows a turn, and how much speed and height it loses.
   Typical findings: wings add little yaw authority, high nose rates bleed speed, path radius grows with speed squared. **[SOFT]**
3. **Read what MES actually loaded**: `/MES.Info.GetGridBehavior` (`/MES.IGGB`) prints the live autopilot flags, including `LevelWithGravity`.
4. **Find silent no-ops**: run `scripts/audit_unknown_tags.py` over your behavior folder; MES never reads a tag its parser does not know (a typo, or a tag from another profile type).
5. **Judge thrust after manipulation.** The prefab's thruster blocks are not its real thrust when its spawn group's manipulation profile sets `[ConfigureSpecialNpcThrusters:true]` with `[NpcHydroThrustForceMultiply:]` (or the Ion and Atmo versions): that multiplies every thruster of the type on the grid, lift and brakes included. MES also drives forward thrust only at a full override, never a partial one (`ThrustSystem.cs`, `SetZ` with strength 1), so a ship whose forward thrust far outweighs its brakes jumps its speed on every correction. No autopilot tag softens that: use fewer or smaller forward thrusters in the prefab, or the multiplier if lift and brakes can lose the same share. **[HARD]**

## 6. Debugging aircraft (commands are in `diagnostics_and_troubleshooting.md`, section B)

- **Guns silent while the plane lines up**: `/MES.BehaviorDebug.Weapon.true`. Each gun logs `NoAmmo`, `StaticWeaponNotAligned` (the flying is the problem, see 3A) or `ReadyToFire` + "Start Fire" (MES is firing; if nothing comes out, check 3B).
- **Yaws at the target but never pitches**: `/MES.IGGB` and look for `LevelWithGravity`; see section 2 above and 6D.
- **Speed is wrong**: `/MES.IGGB` (AutoPilot section, `Forward Thrust Mode`) shows the thrust branch ("Brake To Desired Speed", "Drifting At Desired Speed", "Thrust Angle Not Matched").
- **A spawn never produces the aircraft**: `/MES.SpawnDebug.SpawnGroup.true` prints why each group was rejected (for example "Could Not Get Valid NPC Faction" when the group's `FactionOverride` does not exist in the world). Without it the log only says "Eligible SpawnGroup Count 0".

## 7. Escort wingmen that hold their slot

Applies to aircraft (and fast hover craft) flying MES's `Escort` behavior on a leader's `[EscortOffsets:]`.

- **Overshoot and turnaround [mechanism HARD, SOFT seen].** An escort flies at its slot, a waypoint fixed to the leader. Once the slot is more than 90° off its nose it gets no forward thrust and turns back toward it (`ThrustSystem.cs`, forward axis). An aircraft that passes its slot by a few metres therefore swings around, falls behind and repeats, and soon loses the formation. Aircraft brake weakly (few reverse thrusters; without `[SlowDownOnWaypointApproach:true]` only over-speed braking applies), which makes the overshoot likely.
- **Speed matching is the fix** (`Escort.cs:107-128`). Within `[EscortSpeedMatchMaxDistance:]` the speed cap scales from the leader's speed, at `[EscortSpeedMatchMinDistance:]`, up to the escort's `IdealMaxSpeed` at the max distance.
  - With a small minimum (10 m) the escort reached the slot faster than the leader and overshot it. Shortening the max distance made it worse.
  - **Field-tested (suggestion):** escort `IdealMaxSpeed` 150 behind a leader at 40-120 m/s, max distance 300 m, `MaxSpeedTolerance` 5, minimum raised in steps to 170 m: the escort reaches the leader's speed long before the slot and holds it.
  - The cost: the escort settles behind its slot, roughly at the minimum distance, so put the slot ahead of where the wing should fly (negative Z, about half the minimum distance).
  - Ground and hover escorts at 35-110 m/s did well with much smaller values: minimum 20 m, max 200 m, `MaxSpeedTolerance` 2.
- **Slot geometry.** `EscortOffsets` are in the leader's frame (+X right, +Y up, +Z behind its Remote Control). A slot swings sideways at the leader's turn rate times its distance from the leader, so closer slots move less in turns. A slot far ahead flips behind the wing when the leader reverses and forces a turnaround.
- **Turn rate and speed.** Give the escort at least the leader's yaw multiplier, or it falls behind in every turn. A leader slower than the escort's `IdealMaxSpeed` (30 m/s of headroom worked) leaves it room to catch up.
- **Disrupting manoeuvres.** A barrel roll or random strafe on the leader throws the escort off its slot. If your triggers start them, block them while the grid has escorts.
