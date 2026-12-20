# Stringwatch report

**Reviewed** by Weiting Wang at 2026-12-19T20:38:41+00:00: Checked all 5 against the scripts and the defined names: 3 fixes are right, Hut has no single answer (Hit/Hurt), Attack+combo is built at runtime; Debug.Log and Player correctly not flagged (fingerprint `7bf415346706`)

Exit: `done`
Scripts checked: 3, not checked: 0

| file:line | kind | name | verdict | suggested fix |
|---|---|---|---|---|
| Assets/Scripts/EnemyHit.cs:11 | tag | `Enemey` | error | Enemy |
| Assets/Scripts/EnemyHit.cs:13 | animator_param | `Hut` | error | (no single answer) |
| Assets/Scripts/EnemyHit.cs:14 | animator_param | `"Attack" + combo` | unverifiable |  |
| Assets/Scripts/EnemyHit.cs:15 | shader_prop | `_RimPowr` | error | _RimPower |
| Assets/Scripts/SwordGlow.cs:9 | shader_prop | `_GlowColour` | error | _Glow_Color |

## Calls not checked

The object's type could not be worked out, so these were not guessed:

- Assets/Scripts/SwordGlow.cs:10 `_GlowActive`
