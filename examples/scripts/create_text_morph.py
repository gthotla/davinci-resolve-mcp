"""Create a professional Fusion text morph composition using expressions.

Text "DAVINCI" morphs into "RESOLVE" with character-by-character animation.
3 seconds at project frame rate (detected automatically).

Uses expressions for animation (keyframes not supported by Resolve Python API).
"""
from __future__ import annotations

from src.resolve_api import ResolveAPI

TEXT_A = "DAVINCI"
TEXT_B = "RESOLVE"
TOTAL_DURATION_S = 3.0  # target duration in seconds

# ── Setup ──────────────────────────────────────────────────────────────
api = ResolveAPI()
clips = api.clips.list_clips()
vc = [c for c in clips if c.track_type == "video"]
raw = api.clips.find_timeline_item(vc[0].id)

# Detect FPS
resolve = api.connection.resolve
pm = resolve.GetProjectManager()
prj = pm.GetCurrentProject()
tl = prj.GetCurrentTimeline()
fps = float(tl.GetSetting("timelineFrameRate"))
print(f"Detected FPS: {fps}")

DUR = TOTAL_DURATION_S
P1 = DUR * 0.22   # end of phase 1 (text A fade in)
P2 = DUR * 0.67   # end of phase 2 (cross-fade complete)
P3 = DUR           # end

# Frame-based durations (for expression readability)
F1 = int(fps * P1)     # ~20 frames at 30fps
F2 = int(fps * P2)     # ~60 frames at 30fps
F3 = int(fps * P3)     # ~90 frames at 30fps

print(f"Timing: P1={P1:.3f}s ({F1}f), P2={P2:.3f}s ({F2}f), P3={P3:.3f}s ({F3}f)")

cnt = raw.GetFusionCompCount()
fc = raw.GetFusionCompByIndex(cnt) if cnt > 0 else raw.AddFusionComp()


def make_tool(name: str, x: int, y: int):
    tool = fc.AddTool(name, x, y)
    if tool is None:
        raise RuntimeError(f"Failed to create tool: {name}")
    return tool


def connect(output_tool, output_attr: str, input_tool, input_attr: str):
    input_tool.ConnectInput(input_attr, output_tool)


def find_input(tool, input_id: str):
    for k, v in tool.GetInputList().items():
        if v.ID == input_id:
            return v
    return None


def set_expr(tool, input_id: str, expr: str):
    inp = find_input(tool, input_id)
    if inp is None:
        print(f"  WARNING: input '{input_id}' not found on {tool.Name}")
        return False
    inp.SetExpression(expr)
    return True


# ── Clear comp ────────────────────────────────────────────────────────
for i, t in list(fc.GetToolList().items()):
    if t.ID not in ("MediaOut", "Left", "Right"):
        t.Delete()

# ── Create Node Tree ──────────────────────────────────────────────────
bg = make_tool("Background", -32768, 16384)
bg.SetInput("Width", 1920)
bg.SetInput("Height", 1080)
bg.SetInput("Red", 0.0)
bg.SetInput("Green", 0.0)
bg.SetInput("Blue", 0.0)
bg.SetInput("Alpha", 0.0)

text_a = make_tool("TextPlus", -16384, 8192)
text_a.SetInput("StyledText", TEXT_A)
text_a.SetInput("Size", 0.085)
text_a.SetInput("Red", 1.0)
text_a.SetInput("Green", 1.0)
text_a.SetInput("Blue", 1.0)
text_a.SetInput("Alpha", 1.0)
text_a.SetInput("Center", (0.5, 0.5))
text_a.SetInput("HorizontalAlignment", 1)
text_a.SetInput("VerticalAlignment", 1)
text_a.SetInput("Font", "Arial")
text_a.SetInput("Style", "Bold")

text_b = make_tool("TextPlus", -8192, 8192)
text_b.SetInput("StyledText", TEXT_B)
text_b.SetInput("Size", 0.085)
text_b.SetInput("Red", 1.0)
text_b.SetInput("Green", 1.0)
text_b.SetInput("Blue", 1.0)
text_b.SetInput("Alpha", 1.0)
text_b.SetInput("Center", (0.5, 0.5))
text_b.SetInput("HorizontalAlignment", 1)
text_b.SetInput("VerticalAlignment", 1)
text_b.SetInput("Font", "Arial")
text_b.SetInput("Style", "Bold")

merge1 = make_tool("Merge", -8192, 0)
connect(bg, "Output", merge1, "Background")
connect(text_a, "Output", merge1, "Foreground")

merge2 = make_tool("Merge", 0, -8192)
connect(merge1, "Output", merge2, "Background")
connect(text_b, "Output", merge2, "Foreground")

glow = make_tool("Glow", 8192, -16384)
glow.SetInput("Filter", "Fast Gaussian")
glow.SetInput("Glow", 0.0)
glow.SetInput("Red", 1.0)
glow.SetInput("Green", 1.0)
glow.SetInput("Blue", 1.0)
glow.SetInput("Alpha", 1.0)

transform = make_tool("Transform", 16384, -16384)
transform.SetInput("Size", 1.0)
transform.SetInput("Center", (0.5, 0.5))

connect(merge2, "Output", glow, "Input")
connect(glow, "Output", transform, "Input")

for i, t in fc.GetToolList().items():
    if t.ID == "MediaOut":
        connect(transform, "Output", t, "Input")
        break

print("\nNode tree:")
for i, t in fc.GetToolList().items():
    print(f"  [{i}] {t.Name} ({t.ID})")

# ── Expressions ───────────────────────────────────────────────────────
# Phase 1 (0 to P1):   Show Text A (Merge2.Blend = 0)
# Phase 2 (P1 to P2):  Blend 0→1 (cross-fade A→B)
# Phase 3 (P2 to P3):  Overshoot settle

XFADE_START = P1
XFADE_END = P2
XFADE_DUR = P2 - P1

SETTLE_START = P2
SETTLE_END = P3
SETTLE_DUR = P3 - P2

ok = set_expr(merge2, "Blend",
    f"clamp((time - {XFADE_START:.3f}) / {XFADE_DUR:.3f}, 0, 1)")
print(f"  Merge2.Blend: {'OK' if ok else 'FAIL'}")

ok = set_expr(glow, "Glow",
    f"(time > {XFADE_START:.3f} and time < {XFADE_END:.3f}) "
    f"and 0.5 * sin(3.14159 * (time - {XFADE_START:.3f}) / {XFADE_DUR:.3f}) or 0")
print(f"  Glow.Glow: {'OK' if ok else 'FAIL'}")

ok = set_expr(transform, "Size",
    f"time < {SETTLE_START:.3f} and 1.0 or "
    f"1.0 + 0.16 * (time - {SETTLE_START:.3f}) * ({SETTLE_END:.3f} - time)")
print(f"  Transform.Size: {'OK' if ok else 'FAIL'}")

# Follower modifiers
try:
    fc.RunScript("""
for _, id in ipairs({"TextPlus1", "TextPlus2"}) do
    local t = comp:FindToolByID(id)
    if t then
        local f = t:AddModifier("Follower")
        if f then f.Delay = 0.04 f.Speed = 1.0 end
    end
end
""")
    print("  Follower modifiers: OK")
except Exception as e:
    print(f"  Follower modifiers: FAIL ({e})")

fc.CurrentFrame = 0
api.projects.save_project()
print("\nDone — expressions-based text morph composition saved.")
