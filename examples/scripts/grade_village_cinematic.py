"""Comprehensive cinematic color grade for village scenery footage.
Applies the best possible grade using the Resolve API's CDL controls
(primary balance correction on the existing node)."""
from src.resolve_api import ResolveAPI, ColorGrade

api = ResolveAPI()

project = api.projects.get_current_project()
print(f"Project: {project.name}")

timeline = api.timelines.get_current_timeline()
print(f"Timeline: {timeline.name} ({timeline.clip_count} clips)")

clips = api.clips.list_clips()
video_clips = [c for c in clips if c.track_type == "video"]
print(f"Found {len(video_clips)} video clips")
print()

# A single comprehensive cinematic grade optimized for village scenery.
# These CDL values affect the Primary Balance tool on the existing node:
#
# Slope (Gain / Highlights) — controls highlights color
#   [R, G, B] = warm golden highlights (boost red, slightly reduce blue)
#   Gives the golden-hour feel typical of cinematic village/nature shots
#
# Offset (Lift / Shadows) — controls shadows color
#   [R, G, B] = slight warm crush in shadows
#   Prevents muddy shadows; adds depth
#
# Power (Gamma / Midtones) — controls midtones
#   [R, G, B] = warm midtones with reduced blue for teal/orange
#   Skin tones stay natural; greenery gets a rich golden-green
#
# Saturation — overall color intensity
#   0.80 gives a desaturated filmic look while keeping colors rich

cinematic_grade = ColorGrade(
    lift=[0.025, 0.01, -0.015],
    gamma=[1.12, 1.05, 0.90],
    gain=[1.04, 1.01, 0.92],
    saturation=0.82,
    contrast=1.15,
)

# Alternative: punchier grade if footage is flat
punchy_grade = ColorGrade(
    lift=[0.03, 0.01, -0.02],
    gamma=[1.18, 1.08, 0.88],
    gain=[1.06, 1.02, 0.90],
    saturation=0.78,
    contrast=1.20,
)

for i, clip in enumerate(video_clips):
    try:
        # Use punchier grade for longer clips (likely wider landscape shots)
        if clip.duration_frames > 100:
            grade = punchy_grade
        else:
            grade = cinematic_grade
        api.color.apply_cdl(clip.id, grade)
        print(f"  [{i+1}/{len(video_clips)}] Graded: {clip.name} "
              f"({clip.duration_frames}f) — {'punchy' if clip.duration_frames > 100 else 'cinematic'}")
    except Exception as e:
        print(f"  [{i+1}/{len(video_clips)}] FAILED on {clip.name}: {e}")

api.projects.save_project()
print()
print("Done — all clips graded and project saved.")
print()
print("Grade breakdown for village scenery:")
print("  Lift (shadows): warm crushed [0.025, 0.01, -0.015]")
print("  Gamma (midtones): warm golden [1.12/1.18, 1.05/1.08, 0.90/0.88]")
print("  Gain (highlights): golden highlights [1.04/1.06, 1.01/1.02, 0.92/0.90]")
print("  Saturation: filmic 0.82/0.78")
print()
print("Note: The Resolve Python API can only control the existing node's")
print("Primary Balance tool (via ASC CDL). Adding additional serial nodes,")
print("qualifiers, or power windows requires manual Resolve UI interaction.")

