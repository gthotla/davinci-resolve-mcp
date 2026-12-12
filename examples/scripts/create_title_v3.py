"""Create Fusion title composition on first clip with white text."""
from src.resolve_api import ResolveAPI

api = ResolveAPI()
clips = api.clips.list_clips()
video_clips = [c for c in clips if c.track_type == "video"]
first = video_clips[0]
raw = api.clips.find_timeline_item(first.id)
print(f"Creating title on: {first.name} ({first.duration_frames}f)")

# Remove existing Fusion comps
for idx in range(1, raw.GetFusionCompCount() + 1):
    old = raw.GetFusionCompByIndex(idx)
    raw.DeleteFusionCompByName(old.Name)

# Create fresh comp
fc = raw.AddFusionComp()

# Add tools
text = fc.AddTool("TextPlus", -16384, -16384)
merge = fc.AddTool("Merge", -8192, 0)
tools = fc.GetToolList()
media_in = tools[3]
media_out = tools[4]

# Reconnect pipeline
media_out.ConnectInput("Input", None)
merge.ConnectInput("Background", media_in)
merge.ConnectInput("Foreground", text)
media_out.ConnectInput("Input", merge)

# Set text properties via SetInput
text.SetInput("StyledText", "TELANGANA VILLAGE")
text.SetInput("Size", 0.07)
text.SetInput("Red", 1.0)
text.SetInput("Green", 1.0)
text.SetInput("Blue", 1.0)
text.SetInput("Alpha", 1.0)
text.SetInput("Center", (0.5, 0.15))
text.SetInput("Font", "Arial")
text.SetInput("Style", "Bold")
text.SetInput("HorizontalAlignment", 1)
text.SetInput("VerticalAlignment", 1)

# Verify
for key in ["StyledText", "Size", "Red", "Green", "Blue", "Alpha", "Center", "Font", "Style"]:
    val = text.GetInput(key)
    print(f"  {key}: {val}")

for i, t in fc.GetToolList().items():
    print(f"  Tool {i}: {t.Name} ({t.ID})")

api.projects.save_project()
print("Done — title composition created and saved.")
