# Route Navigation (`[BehaviorName:RouteNavigation]`)

NPCs that travel a network of hand-placed **nodes** joined by **routes**, with two-way traffic lanes and a queue at each node. Read this before writing `Nodes.xml` / `Routes.xml` or any `*NodeId` / `*RouteNavigation*` tag.

**[HARD] Needs MES 2.78.00 or later** (PR #514). Up to 2.77.02 none of these tags or commands exist, and a behavior named `RouteNavigation` matches no subclass. Everything below is read in the 2.78.00 source, not tested in game. Code: `Behavior/RouteNavigation.cs`, `Behavior/Subsystems/AutoPilot/RouteNavigation/` and `RouteNavigationSystem.cs`.

It steers with gyros and thrusters through the normal autopilot, so it does not drive a wheeled rover. `NauticalRoutes` ([`third_party_integrations.md`](third_party_integrations.md) §4) is a separate, older system with its own route files.

## 1. The Network Files

MES reads `Data\RouteNavigation\Nodes.xml` and `Data\RouteNavigation\Routes.xml` from **every** mod in the world; the file names are fixed. All mods share one network, and a repeated `Id` replaces the one from the earlier mod, so prefix every ID. A file that fails to deserialize is skipped whole (MES log).

| File | Entry | Elements (default) |
| :--- | :--- | :--- |
| `Nodes.xml` (`<Nodes>`) | `<Node Id="">` | `Active` (true), `Radius` (100), `NodeReservationDistance` (100), `PlanetName` + `<Direction X Y Z/>` + `Height`, **or** `<WorldCoordinate X Y Z/>`, `<IncomingRoutes><Route>`, `<OutgoingRoutes><Route>`, `<Tags><Tag>` |
| `Routes.xml` (`<Routes>`) | `<Route Id="">` | `Active` (true), `RouteType` (`Standard`, or `CoordinateTransition` for a jump between two nodes with no coordinates), `Bidirectional` (false), `RequiresFlying` (false), `LaneOffset` (25), `LaneRotation` (0), `RouteCoordinateTolerance` (10), `PlanetName` + `<PlanetRelativeCoordinates><PlanetRelativeCoordinate X Y Z Height/>`, **or** `<WorldCoordinates><WorldCoordinate X Y Z/>`, `<Tags><Tag>` |

- **The node names its routes, not the other way round**: a route starts at the node that lists it under `OutgoingRoutes` and ends at the node that lists it under `IncomingRoutes`. A route missing either end logs `has an unresolved endpoint`.
- A non-empty `PlanetName` makes the entry planet-relative. Mixing both position forms leaves the node unresolved, and NPCs ignore it.
- `X Y Z` of a planet-relative entry is the up direction at that spot and is used as written, so give a unit vector: `Height` is multiplied by its length. Create entries in game and export them to get this right.
- **On a planet `Height` is not the flight altitude**: each waypoint is clamped between the autopilot's `[MinimumPlanetAltitude:]` and `[IdealPlanetAltitude:]` (`GetAdjustedPlanetRelativePosition`).

**Build it in game** (admin): `/MES.RNAV` copies an overview. `/MES.RNAV.Create`, `.Edit`, `.Delete`, `.Export`, `.Reset`, `.Diagnose` and `.Visualize` each copy their own usage text when typed alone. Start with `/MES.RNAV.Create.Node.<Id>` and `/MES.RNAV.Create.Route.<Id>` at your position, and finish with `/MES.RNAV.Export.Node.All` / `.Export.Route.All`.

> [!CAUTION]
> **[HARD] Network changes are never saved.** Edits made by command and by actions (§3) live in memory; a world load or `/MES.RNAV.Reset.All` rebuilds the network from the mod files. Export before you reload, and have an Event or a `Session` trigger re-apply any state (a closed route, an added tag) that must outlast a restart.

## 2. Setting Up an Encounter

| Where | Tags |
| :--- | :--- |
| `[RivalAI Behavior]` | `[BehaviorName:RouteNavigation]`; the default autopilot is `RAI-Generic-Autopilot-RouteNavigation` |
| `[MES Spawn Conditions]` | `[DestinationNodeId:]`, `[NextDestinationNodeId:]`, `[SpawnNodeId:]` |
| `[RivalAI Spawn]` | `[SpawnNodeId:]`, which overrides the one in the spawn conditions |
| `[RivalAI Autopilot]` | `[CanNavigateFlyingRoutes:]` (true), `[HasNodePriority:]` (false), `[RequiredTags:]`, `[ExcludedTags:]` |

- `[SpawnNodeId:]` does not place the grid: it names the node to fly to first. Without it the NPC joins at the closest node or route coordinate that leads to the destination.
- `[RequiredTags:]` needs **every** tag on **every** node and route of the path, both ends included; one tag from `[ExcludedTags:]` rules a node or route out.
- **The NPC retreats** when no entry point or path to the destination exists, when it has had no valid destination for 60 s, and 10 s after reaching its destination with no new one set. Set the next one from an action on `BehaviorTriggerE`, or ahead of time with `[NextDestinationNodeId:]`.
- **One NPC holds a node at a time**; the others wait outside `Radius` + `NodeReservationDistance`. `[HasNodePriority:true]` moves it up the queue, and a holder that takes over 120 s to arrive or leave loses the node to the next in line.
- **Give a hauler a `[TargetData:]` it rarely matches**: any target it acquires pulls it off the route until the target is lost, and it then rejoins at the closest entry point.

| Trigger | Fires when the NPC |
| :--- | :--- |
| `BehaviorTriggerA` / `B` | comes into engage range / falls out of disengage range |
| `BehaviorTriggerC` / `D` | starts / ends a hold asked for with `[BehaviorSpecificEventA:true]` (length: `[WaypointWaitTimeTrigger:]`) |
| `BehaviorTriggerE` | reaches its destination |
| `BehaviorTriggerF` | joins the network |
| `BehaviorTriggerG` | passes a route coordinate, only on the route it joined by |

The code also sets `BehaviorTriggerH` when the NPC leaves a node for the next route, but `TriggerSystem.cs` has no `BehaviorTriggerH` type, so a trigger of that type never fires.

## 3. Actions, Conditions and Variables

- **This NPC** (`[RivalAI Action]` only): `[SetDestinationNodeId:]`, `[SetNextDestinationNodeId:]` (an unknown node is refused with an Error log line). Each travel rule has a gate, a value and an undo:

| Gate | Value | Back to the autopilot profile |
| :--- | :--- | :--- |
| `[SetCanNavigateFlyingRoutes:true]` | `[SetCanNavigateFlyingRoutesOverrideTo:]` | `[UnsetCanNavigateFlyingRoutesOverride:true]` |
| `[SetRequiredRouteNavigationTags:true]` | `[SetRequiredRouteNavigationTagsOverrideTo:]` | `[UnsetRequiredRouteNavigationTagsOverride:true]` |
| `[SetExcludedRouteNavigationTags:true]` | `[SetExcludedRouteNavigationTagsOverrideTo:]` | `[UnsetExcludedRouteNavigationTagsOverride:true]` |

  The undo needs the gate too.
- **The network** (`[RivalAI Action]` and `[MES Event Action]`): pick with `[AffectNodes:]` (IDs) and/or `[AffectNodesByTags:]` (any one tag matches), then `[ChangeNodeActive:true]` + `[NodeActive:]`, and/or `[ChangeNodeTags:true]` + `[ClearNodeTags:]`, `[AddNodeTags:]`, `[RemoveNodeTags:]`. Routes have the same set with `Route` in place of `Node`. Both `NodeActive` and `RouteActive` default to **false**, so the gate alone closes it.
- **`[RivalAI Condition]`**: `[NodeToCheck:]` with `[CheckNodeActive:true]` + `[NodeActive:]`, or `[CheckNodeTags:true]` + `[NodeRequiredTags:]`/`[NodeExcludedTags:]`; the same with `Route`. A node or route that does not exist fails the condition.
- **Text variables** in the node and route ID tags: `{RouteNav.ClosestNodeId}`, `{RouteNav.RandomNodeId}` (never the spawn, current or next destination node), `{RouteNav.DestinationNodeId}`, `{RouteNav.NextDestinationNodeId}`. They need an NPC whose behavior is running, so they never resolve in Events or in the spawn conditions' `[SpawnNodeId:]`, which is read while the grid spawns. That tag does take `{NPC.Faction}`, `{Pattern.X}`, `{SandboxVariable.X}` and the other types (`profiles_and_tags.md` §5).
