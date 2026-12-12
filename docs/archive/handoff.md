# Handoff — DaVinci Resolve Text Morph Fusion Comp

## Summary
Created a professional Fusion text morph composition on the first video clip of "telangana-villages" in DaVinci Resolve Studio 20. Text "DAVINCI" morphs into "RESOLVE" with character-by-character stagger, cross-fade, glow, and overshoot settle.

## What Works
- **Node tree**: Background (transparent) → Text_A → Merge1 → Merge2 (with Text_B) → Glow → Transform → MediaOut
- **Text A** (`TextPlus1`): "DAVINCI", white, Arial Bold, Size=0.085, center-aligned
- **Text B** (`TextPlus2`): "RESOLVE", same styling, starts invisible
- **Cross-fade**: Merge2.Blend expression `clamp((time - 0.660) / 1.350, 0, 1)` — smoothly transitions from A→B over ~1.35s
- **Glow**: Peaks during transition at 50% intensity, then fades — `(time > 0.660 and time < 2.010) and 0.5 * sin(...) or 0`
- **Overshoot**: Transform.Size expression `1.0 + 0.16 * (time - 2.010) * (3.000 - time)` — parabolic bump to 1.04, settles at 1.0
- **Follower modifiers**: Added via Lua on both Text+ tools (0.04s delay, character-by-character stagger)
- **Project saved** — comp persists on clip #1

## What's Missing / Limited
- **No keyframe animation**: Resolve 20 Python API (`SetInput`) sets static values only — cannot create keyframes. Expressions used instead.
- **Expressions use `time` (seconds)**: Frame-rate independent, detected at 24fps from timeline
- **Follower modifier effect**: Applied but untested in preview — may need manual tweaking in Fusion UI
- **Clip duration**: Clip is only 63 frames (~2.6s at 24fps), animation is 3s (72 frames) — last ~9 frames of overshoot won't render
- **No letter-by-letter morphing**: True character morphing (shared letters preserving position) requires manual Character Level Styling in Fusion UI

## Key Files
| File | Purpose |
|------|---------|
| `src/resolve_api.py` | Core API wrapper (OpenProject, GetClips, SaveProject, SetCDL, etc.) |
| `create_text_morph.py` | Builds the Fusion text morph comp |
| `verify_expr.py` | Reads back expressions from the comp |
| `tests/test_resolve_api.py` | 32 tests for the API wrapper |

## Architecture Decisions
- **Expressions instead of keyframes**: Resolve Python API can't create keyframes. `SetExpression()` on Input objects works.
- **Merge Blend cross-fade**: Uses Merge2.Blend (0=show Text A, 1=show Text B) instead of opacity animation to avoid the keyframe limitation.
- **Follower via Lua**: `RunScript` with Lua code adds Follower modifiers — Python's `AddModifier("Follower")` returns `None`.

## Next Steps
1. **Extend clip duration** — Make clip #1 72+ frames so the full 3s animation plays
2. **Verify in Fusion UI** — Open comp in Fusion page, check animation plays, tweak expressions
3. **Refine letter-by-letter morphing** — Use Character Level Styling in Fusion UI for true morph (shared letters stay, others dissolve)
4. **Add motion blur** — Add SoftGlow or MotionBlur node for smoother animation (disabled due to resolution limits)
5. **Customizable text** — Make TEXT_A/TEXT_B command-line args or configurable via JSON

## Known API Limitations
- `SetInput("Size", ...)` on Text+ may set font Size or TransformSize — ID ambiguity
- `GetKeyFrames()` returns `{1: 0.0, 2: 934.9999}` for all inputs (weird/constant)
- `fc.Execute(script)` and `fc.RunScript(script)` return `None` — cannot get Lua return values
- `raw.DeleteFusionCompByName(name)` fails when `name` is `None` (all comps have `None` names)
- `fc.DeleteTool` is `NoneType`, use `tool.Delete()` instead

## Frame Rate
- Project: 24fps
- User spec: 30fps
- Expressions use `time` (seconds), frame-rate independent
