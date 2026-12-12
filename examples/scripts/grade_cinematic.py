"""Apply cinematic color grade to all clips in the current Resolve project."""
from src.resolve_api import ResolveAPI, ColorGrade

api = ResolveAPI()

project = api.projects.get_current_project()
print(f"Project: {project.name}")

timeline = api.timelines.get_current_timeline()
print(f"Timeline: {timeline.name} ({timeline.clip_count} clips)")

clips = api.clips.list_clips()
video_clips = [c for c in clips if c.track_type == "video"]
print(f"Found {len(video_clips)} video clips")

cinematic_grade = ColorGrade(
    lift=[0.02, 0.01, 0.0],
    gamma=[1.1, 1.0, 0.95],
    gain=[1.0, 1.0, 0.98],
    saturation=0.85,
    contrast=1.15,
)

for clip in video_clips:
    try:
        api.color.apply_cdl(clip.id, cinematic_grade)
        print(f"  Graded: {clip.name}")
    except Exception as e:
        print(f"  Failed on {clip.name}: {e}")

api.projects.save_project()
print("Done - project saved.")

