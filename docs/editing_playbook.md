# Resolve MCP Editing Playbook

Professional editorial vocabulary mapped to `resolve-mcp` tools, plus the
hard constraints of DaVinci Resolve 20's scripting API. Read this before
driving an edit session.

## The post-production pipeline

Work in this order; each stage assumes the previous one is done:

1. **Logging & organization** — import media, build bins, color-tag and
   flag selects. Tools: `import_media`, `create_bin`, `open_bin`,
   `move_media_to_bin`, `color_clip`, `flag_media`.
2. **Assembly** — lay selects end-to-end in story order, no polish.
   Tools: `place_media`, `create_timeline_from_clips`.
3. **Rough cut** — structure and pace are right, timing loose.
   Tools: `delete_clips(ripple=true)`, `add_marker` for notes,
   `list_clips` + durations to analyze pacing.
4. **Fine cut** — frame-accurate trims, split edits, B-roll coverage.
5. **Picture lock** — the cut is final. `duplicate_timeline` as backup,
   `lock_track` everything after.
6. **Sound** — dialogue clean, music to picture. Tools:
   `auto_sync_audio`, `insert_audio_at_playhead`,
   `get_item_audio_mapping`, `enable_track` for A/B.
7. **Color** — balance → match → look. Tools in `color.py`.
8. **Finishing & delivery** — subtitles, QC, render queue.

## Core grammar

| Editor term | Meaning | Tool(s) |
|---|---|---|
| Three-point edit | In/out on source + position on timeline determine the edit | `set_source_marks` + `set_playhead`/`set_timeline_marks` + `place_media` |
| Four-point edit | In/out on both source AND timeline (duration conflict resolved by Resolve) | `set_source_marks` + `set_timeline_marks` + `place_media` |
| Hard cut | Clip A ends, clip B begins, no transition | default result of any placement |
| Ripple delete / trim | Removing material closes the gap behind it | `delete_clips(ripple=true)` |
| Leaving a gap | Delete without ripple leaves black | `delete_clips(ripple=false)` |
| J-cut | Audio of next shot starts BEFORE its picture | `place_media` twice: audio-only (`media_type="audio"`) at earlier `record_frame`, then video |
| L-cut | Audio of current shot continues OVER next picture | same technique with later audio out-point |
| B-roll coverage | Supplementary shots layered over dialogue | `place_media` with higher `track_index` |
| Slip | Change which part of source plays without moving the clip | `place_media` replacement at same `record_frame` with different `source_in/out` |
| Take selector | Alternate performances stacked on one clip | `add_take`, `list_takes`, `select_take`, `finalize` |
| Match-frame grade | Copy hero shot's grade across a scene | `copy_grade` |
| Version stack | Multiple grade looks kept per clip | `add_color_version` / `load_color_version` |
| Picture-in-picture / splitscreen | Composite blend of stacked clips | `transform_clip` (Pan/Zoom/Crop) + `set_composite_mode` |
| Speed change look | Frame interpolation method for retimed clips | `transform_clip` with `RetimeProcess` / `MotionEstimation` keys |

## Color methodology

1. **Balance first**: neutralize every shot (`apply_cdl_grade` with
   lift≈0, gamma≈1, gain≈1, saturation≈1).
2. **Match the scene**: grade the hero shot, then `copy_grade` to its
   neighbors; fine-tune outliers individually.
3. **Creative look last**: push the look modestly (saturation 0.8–1.1);
   save as `add_color_version("look-name")` so you can A/B later.
4. LUTs apply per node (`set_node_lut`) only if Resolve has already
   discovered them — call `refresh_lut_list` after adding .cube files.
5. Targeted work uses AI masks: `create_magic_mask`, then grade.

## Delivery specs quick reference

| Platform | Container/codec | Notes |
|---|---|---|
| YouTube HD | mp4 / H.264, 1920x1080, High quality | standard loudness -14 LUFS (mix manually) |
| Vertical social | reframe first via `smart_reframe_clip` to 1080x1920 | check crops with `export_frame_still` |
| Broadcast | mxf/ProRes variants via presets | use `load_render_preset` |
| Archive/master | QuickTime ProRes | largest files, edit-friendly |

Render flow: `configure_render` → `add_render_job` → `start_rendering`
→ poll `get_render_job_status` until done. Range renders: pass
`mark_in`/`mark_out` (frames) to `configure_render`.

## Hard API constraints (Resolve 20 scripting)

These are impossible through Python — say so instead of trying:

- **No keyframes from Python.** Animate Fusion comps via
  `set_fusion_expression` (uses `time` in seconds) or author keyframes
  in a `.comp` text file and `import_fusion_comp_file`.
- **No creating serial nodes, qualifiers, or power windows.** Grading is
  ASC CDL (`apply_cdl_grade`) + per-node LUTs only.
- **No trim editor.** Trims/repositions are done by re-placing media
  (`place_media`) or ripple deletes, not by nudging existing cut points.
- `fc.Execute()`/`RunScript()` return None — Lua is fire-and-forget.
- Node count/labels live on the clip's NodeGraph, not TimelineItem.
- `AddRenderJob()` returns a job id string; always poll by id.

## Safety rules

- Confirm with the user before: `delete_clips`, `delete_timeline`,
  `delete_media`, `delete_project`, `reset_grades`, `clear_render_queue`.
- Before risky restructuring: `duplicate_timeline` snapshot.
- After any mutating batch operation: `save_project`.
