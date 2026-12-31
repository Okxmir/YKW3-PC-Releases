# Yo-kai Watch 3 PC • Native online preview

Build IntegratedEngine.ps1 followed by Launcher.ps1. The build reuses the layout object from Engine.ps1 and the existing 1.0.10 resources. Preserve Integrated/Group.cs when rebuilding for the same private group. The test ZIP contains only Launcher.exe. The launcher extracts the verified embedded game runtime at Play. No changes to the public distribution.

## Playing
Use the distant option in Blasters T. Local camp play remains local. For the two Pad apps only, both local and online medal trade use the same Supabase channel, and local and friend battle use a separate shared battle channel. Even the local option in these apps requires Internet and makes hosted sessions visible to other preview users. The game uses its original wireless notice and participant list. One player creates a session. The partner selects that player from the list. A newly advertised session triggers the native refresh when the cursor is idle on Create. X still refreshes manually. Player names come from game data. Nintendo accounts, the Nintendo friend roster and ranked matchmaking are not supplied.

When the leader ends a raid the game returns the team to camp. When a guest abandons individually, the game disconnects that guest and may say that the connection was lost. Finish the normal dialogs and save. Stay idle at camp to return when the leader is available. The game briefly navigates its own wireless menus. Input at camp or during automatic return cancels this attempt. Explicitly leaving the team in camp does not start recovery. The host must keep the same session open with space in the team.

## Implementation
InGame.h inspects native controls and does not render a surface. Match.cs uses a stable UDP endpoint on loopback for each game and encrypted broadcasts scoped to the test group and game mode. Native wireless frames carry the real identity, party and gameplay state. Discovery during recovery is restricted to the same host process and session generation. Game shutdown ends the transport. Board.cs and the previous invite screen are excluded from the build.

Only share with trusted testers. Every holder of this preview shares the application channel keys and can observe the traffic for that mode. This is not an authenticated public matchmaking service. No service-role key or external relay.

## Checks
- QA/N4/Join/rooms.png shows the native list. QA/N4/Join/final.png and Host/final.png show the same team restored after the guest left a raid and the leader returned. Verify the two joining addresses in the guest log are identical.
- QA/N4/Host/afterDefeat.png and Join/afterDefeat.png show the team after a second run. The separate.png pair shows that leaving in camp is respected.
- QA/PadPair.ps1 Med1 Trade and QA/PadPair.ps1 Duel1 Battle -Reverse test mixed options. Use fresh test names for repeat runs. Both guests opened their lists before the host advertised. Compare list.png with rooms.png and check the refresh in jeu.log. The rest of the inputs are recorded in each cmd file.
- QA/Med1 shows the two offers, saves, received medals (complete.png), and selection for a second trade (again.png). QA/Duel1 shows both sides in live combat (fight.png and run3.png).
- QA profiles are copies. All two-player checks use separate local game processes connected through Supabase. Other languages, different PCs, full parties and a victory ending still need coverage.
