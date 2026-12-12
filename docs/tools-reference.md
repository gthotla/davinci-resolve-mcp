# MCP Tools Reference

Reference of all **154** MCP tools exposed by `resolve-mcp` (`*` = required parameter).

## Projects & Databases (19 tools)

| Tool | Parameters | Description |
|------|------------|-------------|
| `list_projects` | - | List all Resolve projects in the current database folder, with the loaded project flagged. |
| `open_project` | `name`* | Open (load) an existing Resolve project by name. |
| `get_current_project` | - | Get info about the currently open Resolve project. |
| `create_project` | `name`* | Create a brand-new empty Resolve project. |
| `delete_project` | `name`* | Delete a project from the current folder. Fails if it is currently loaded. |
| `save_project` | - | Save the currently open project. |
| `close_project` | - | Close the currently open project without saving. |
| `archive_project` | `name`*, `file_path`*, `include_source_media`, `include_render_cache`, `include_proxy_media` | Archive a project to a single .dra file (optionally including source media and render cache) for backup or transfer. |
| `export_project` | `name`*, `file_path`*, `with_stills_and_luts` | Export a project to a .drp file for sharing. |
| `import_project` | `file_path`*, `project_name` | Import a project from a .drp file. |
| `restore_project` | `file_path`*, `project_name` | Restore a project from an archive (.dra) file. |
| `list_project_folders` | - | List subfolders of the current Project Manager folder. |
| `create_project_folder` | `name`* | Create a folder in the Project Manager for organizing projects. |
| `open_project_folder` | `name`* | Navigate the Project Manager into a named folder. |
| `list_databases` | - | List available project databases (Disk/PostgreSQL). |
| `switch_database` | `db_type`*, `db_name`*, `ip_address` | Switch to another project database. Closes any open project. |
| `get_project_setting` | `setting`* | Read a project setting by key (e.g. timelineFrameRate, timelineResolutionWidth, superScale). |
| `set_project_setting` | `setting`*, `value`* | Write a project setting by key. Values are strings, exactly as shown in Resolve's Project Settings UI. |
| `switch_page` | `page`* | Switch the Resolve UI to a page (media/cut/edit/fusion/color/fairlight/deliver). |

## Media Pool (26 tools)

| Tool | Parameters | Description |
|------|------------|-------------|
| `list_media` | - | List clips in the current media pool bin with properties (path, fps, duration, flags). |
| `list_bins` | - | List bins (folders) in the media pool. |
| `create_bin` | `name`* | Create a new bin (folder) inside the current bin for organizing footage. |
| `open_bin` | `name`* | Set the current media pool bin. |
| `delete_bin` | `names`* | Delete one or more bins from the current bin. |
| `import_media` | `paths`* | Import files or folders into the current media pool bin. Returns the created media pool items. |
| `delete_media` | `item_ids`* | Delete media pool items (source clips in bins, not timeline clips) by id. |
| `move_media_to_bin` | `item_ids`*, `bin_name`* | Move media pool items into another bin (organize the pool). |
| `get_media_metadata` | `item_id`*, `key` | Read metadata of a media pool item (all keys, or one key). |
| `set_media_metadata` | `item_id`*, `metadata`* | Write metadata fields onto a media pool item (e.g. Scene, Take, Keywords, Comments). |
| `set_clip_property` | `item_id`*, `property`*, `value`* | Set a clip attribute of a media pool item (e.g. 'Super Scale' = 2/3/4 for AI upscaling). |
| `set_media_color` | `item_id`*, `color`* | Color-tag a media pool item (e.g. Red/Blue/Green) for visual organization; pass 'clear' to remove. |
| `flag_media` | `item_id`*, `color`*, `clear` | Flag a media pool item (e.g. mark selects during logging). |
| `list_media_markers` | `item_id`* | List markers on a media pool item (source-clip notes). |
| `add_media_marker` | `item_id`*, `frame`*, `color`*, `name`*, `note`, `duration` | Add a marker to a media pool item at a source frame. |
| `delete_media_markers` | `item_id`*, `color` | Delete markers on a media pool item by color ('All' supported). |
| `set_source_marks` | `item_id`*, `mark_in`*, `mark_out`*, `mark_type` | Set In/Out marks on a media pool item — the SOURCE side of three-point editing. Frames are relative to the clip start. |
| `get_source_marks` | `item_id`* | Read the In/Out marks set on a media pool item. |
| `clear_source_marks` | `item_id`*, `mark_type` | Clear In/Out marks on a media pool item. |
| `auto_sync_audio` | `item_ids`*, `sync_mode`, `channel` | Sync separate audio with video clips (dual-system sound) by waveform matching or timecode. |
| `transcribe_media` | `item_ids`* | Run Resolve's built-in speech transcription on media pool items (enables audio-based search and auto subtitles). |
| `export_metadata_csv` | `file_path`*, `item_ids` | Export media pool metadata to CSV (optionally only given items). |
| `relink_media` | `item_ids`*, `folder_path`* | Relink offline media pool items to files in a folder on disk. |
| `unlink_media` | `item_ids`* | Unlink (take offline) media pool items from their files. |
| `add_mattes` | `item_id`*, `paths`* | Attach matte images to a media pool item (for Power Windows / masks). |
| `list_mattes` | `item_id`* | List matte file paths attached to a media pool item. |

## Timeline Editing (28 tools)

| Tool | Parameters | Description |
|------|------------|-------------|
| `list_timelines` | - | List all timelines in the current project. |
| `get_current_timeline` | - | Info about the current timeline (name, fps, resolution, clip and track counts, start timecode). |
| `switch_timeline` | `name`* | Make another timeline the active one. |
| `create_timeline` | `name`* | Create a new empty timeline (a fresh 'sequence' to edit into). |
| `duplicate_timeline` | `new_name` | Duplicate the current timeline (e.g. snapshot before a risky recut; standard picture-lock safety practice). |
| `delete_timeline` | `name`* | Delete a timeline by name. |
| `rename_timeline` | `new_name`* | Rename the current timeline. |
| `import_timeline` | `file_path`*, `timeline_name`, `import_source_clips`, `source_clips_path` | Import a timeline from an AAF/EDL/XML/FCPXML/DRT/OTIO file (conform from another NLE). |
| `export_timeline_file` | `file_path`*, `format`*, `edl_subtype` | Export the timeline as EDL/XML/FCPXML/OTIO/DRT/AAF etc. — hand off to sound, VFX or another editor. |
| `list_tracks` | `track_type` | List tracks of the current timeline with lock/enable state. |
| `add_track` | `track_type`, `audio_subtype`, `index` | Add a video/audio/subtitle track. For audio you may pick a channel format (mono/stereo/5.1/adaptive1...). |
| `delete_track` | `track_type`*, `index`* | Delete a track from the timeline by type and index. |
| `lock_track` | `track_type`*, `index`*, `locked`* | Lock/unlock a track — protects it while other work continues. |
| `enable_track` | `track_type`*, `index`*, `enabled`* | Enable/disable (hide/silence) a track without deleting it — useful for A/B passes and versioning. |
| `rename_track` | `track_type`*, `index`*, `name`* | Rename a track (e.g. V2 -> 'B-roll', A1 -> 'Dialogue'). |
| `add_marker` | `frame`*, `color`*, `name`*, `note`, `duration` | Add a colored marker on the timeline (to-dos, notes, section breaks). |
| `list_markers` | - | List all timeline markers with notes. |
| `delete_markers` | `color` | Delete timeline markers by color ('All' supported). |
| `get_playhead` | - | Get the current playhead position as timecode. |
| `set_playhead` | `timecode`* | Move the playhead to a timecode (third point of three-point editing when placing clips). |
| `set_timeline_marks` | `mark_in`*, `mark_out`*, `mark_type` | Set In/Out points on the timeline (the record side of three-point / four-point editing, also scopes render range). |
| `clear_timeline_marks` | `mark_type` | Clear timeline In/Out points. |
| `detect_scene_cuts` | - | Run Resolve's AI shot detection: splits long clips at natural scene changes across the timeline. |
| `create_subtitles_from_audio` | `language`, `preset`, `chars_per_line`, `single_line` | Auto-generate subtitles from dialogue using Resolve's built-in AI transcription (Studio feature). |
| `grab_still` | - | Grab a gallery still of the current frame (for grade reference/contact sheets). |
| `grab_all_stills` | `use_middle_frame` | Grab gallery stills of every clip in the timeline (first or middle frame) — quick look-development contact sheet. |
| `get_timeline_setting` | `setting`* | Read a timeline setting (e.g. timelineFrameRate, timelineResolutionWidth). |
| `set_timeline_setting` | `setting`*, `value`* | Write a timeline setting (resolution, output blur, etc.). |

## Clips & Timeline Items (26 tools)

| Tool | Parameters | Description |
|------|------------|-------------|
| `list_clips` | `timeline_name` | List all clips on the current timeline (video+audio) with frame positions and unique ids. |
| `get_clip_details` | `clip_id`* | Full detail for one timeline clip: transform properties, markers, takes, enabled state and source media properties. |
| `place_media` | `placements`* | Three-point editing: place media into the current timeline. Give source in/out + record frame + track per placement. Placing the same item as separate 'video' then 'audio' placements at offset record frames creates J-cuts / L-cuts. |
| `create_timeline_from_clips` | `name`*, `item_ids`* | Build a new assembly/rough-cut timeline directly from media pool items, appended end to end. |
| `delete_clips` | `clip_ids`*, `ripple` | Delete clips from the current timeline. Set ripple=true to close the gap behind them (ripple delete). |
| `set_clips_linked` | `clip_ids`*, `linked`* | Link or unlink clips (e.g. detach audio from picture). |
| `get_linked_items` | `clip_id`* | List the clips linked to a clip (its audio or picture partner). |
| `transform_clip` | `clip_id`*, `properties`* | Reframe/move a clip on screen: Pan/Tilt/ZoomX/ZoomY/RotationAngle/Crop*/Opacity/Flip/Pitch/Yaw etc. Values follow Resolve Inspector ranges. |
| `get_transform` | `clip_id`* | Read the full transform/inspector property set of a clip. |
| `set_composite_mode` | `clip_id`*, `mode`* | Set how a clip blends with what's below it (Add, Multiply, Screen, Overlay, ...). |
| `set_scaling_mode` | `clip_id`*, `mode`* | How the clip fits the frame when source/timeline resolutions differ: crop, fit, fill or stretch. |
| `enable_clip` | `clip_id`*, `enabled`* | Enable/disable a clip in the timeline (disable = skip it during playback/render without deleting). |
| `color_clip` | `clip_id`*, `color`* | Color-label a timeline clip for organization ('clear' to reset). |
| `flag_clip` | `clip_id`*, `color`*, `clear` | Flag/unflag a timeline clip (review notes, selects). |
| `add_clip_marker` | `clip_id`*, `frame`*, `color`*, `name`*, `note` | Add a marker inside a timeline clip at a clip-relative frame. |
| `list_clip_markers` | `clip_id`* | List markers on a timeline clip. |
| `delete_clip_markers` | `clip_id`*, `color` | Delete markers on a timeline clip by color. |
| `list_takes` | `clip_id`* | List takes in a clip's take selector (alternate takes from multicam/pickups workflows). |
| `add_take` | `clip_id`*, `item_id`*, `source_in`, `source_out` | Add an alternate take to a clip (builds a take selector). |
| `select_take` | `clip_id`*, `take_index`*, `finalize` | Select (and optionally finalize) a take by index — switch to another performance. |
| `delete_take` | `clip_id`*, `take_index`* | Delete one take from the take selector. |
| `list_color_versions` | `clip_id`*, `version_type` | List saved color grades (versions) on a clip — grade alternatives kept side by side. |
| `add_color_version` | `clip_id`*, `name`*, `version_type` | Save the current grade as a named version on the clip before trying another look. |
| `load_color_version` | `clip_id`*, `name`*, `version_type` | Switch a clip to another saved grade version. |
| `delete_color_version` | `clip_id`*, `name`*, `version_type` | Delete a named color version from a clip. |
| `update_raw_sidecar` | `clip_id`* | Write camera-metadata changes back to the BRAW/RMD sidecar file of a clip's source media. |

## Color Grading (19 tools)

| Tool | Parameters | Description |
|------|------------|-------------|
| `apply_cdl_grade` | `clip_id`*, `lift`, `gamma`, `gain`, `saturation`, `node_index` | Apply an ASC CDL grade (lift/offset, gamma/power, gain/slope, saturation) to a clip's node — the primary correction. |
| `copy_grade` | `source_clip_id`*, `target_clip_ids`* | Copy the current grade from one clip to others (match shots in a scene). |
| `apply_drx_grade` | `drx_path`*, `clip_ids`*, `grade_mode` | Apply a saved .drx grade (gallery still export) to clips. |
| `reset_grades` | `clip_id`* | Reset every node/grade on a clip back to neutral. |
| `list_color_nodes` | `clip_id`* | List the serial node stack of a clip with labels and LUTs. |
| `set_node_lut` | `clip_id`*, `node_index`*, `lut_path`* | Apply a LUT to a specific node of a clip. The LUT must already exist in Resolve's LUT list (3D LUTs folder). |
| `get_node_lut` | `clip_id`*, `node_index`* | Read which LUT is applied on a node. |
| `refresh_lut_list` | - | Make Resolve rescan its LUT folders so newly added .cube files can be used. |
| `toggle_node` | `clip_id`*, `node_index`*, `enabled`* | Bypass or re-enable one node of a clip's grade. |
| `apply_arri_look` | `clip_id`* | Apply the built-in ARRI CDL+LUT (for LogC footage). |
| `export_grade_lut` | `clip_id`*, `file_path`*, `size` | Export a clip's grade as a .cube LUT for use elsewhere. |
| `list_color_groups` | - | List color groups (shared pre/post-clip grade containers). |
| `create_color_group` | `name`* | Create a color group for shared grading across many clips. |
| `delete_color_group` | `name`* | Delete a color group (clips become ungrouped). |
| `assign_to_color_group` | `clip_id`*, `group_name`* | Assign a clip to a color group. |
| `remove_from_color_group` | `clip_id`* | Remove a clip from its color group. |
| `list_gallery_albums` | - | List gallery still albums (reference frames, look libraries). |
| `create_gallery_album` | `name` | Create a new still album in the gallery. |
| `export_gallery_stills` | `folder_path`*, `prefix`*, `format`, `album_name` | Export stills of a gallery album (or the current album) as image files. |

## Fusion (13 tools)

| Tool | Parameters | Description |
|------|------------|-------------|
| `list_fusion_comps` | `clip_id`* | List Fusion compositions attached to a timeline clip. |
| `add_fusion_comp` | `clip_id`* | Attach a new empty Fusion composition to a timeline clip. |
| `delete_fusion_comp` | `clip_id`*, `comp_name`* | Delete a named Fusion composition from a clip. |
| `import_fusion_comp_file` | `clip_id`*, `file_path`* | Import a .comp file onto a clip. THIS is how to get keyframe animation: author keyframes in the .comp text, then import. |
| `export_fusion_comp_file` | `clip_id`*, `file_path`*, `comp_index` | Export a clip's Fusion comp to a .comp file for editing as text. |
| `list_fusion_tools` | `clip_id`*, `comp_index` | List the node tools inside a comp (id, name, RegID). |
| `add_fusion_tool` | `clip_id`*, `reg_id`*, `comp_index` | Add a node to a comp by Fusion RegID (TextPlus, Merge, Background, Glow, Transform, Blur...). |
| `delete_fusion_tool` | `clip_id`*, `tool_name`*, `comp_index` | Delete one node from a comp by its tool name. |
| `set_fusion_input` | `clip_id`*, `tool_name`*, `input_name`*, `value`*, `comp_index` | Set a static value on a comp node input. Static only — for animation use set_fusion_expression or import a .comp file. |
| `get_fusion_input` | `clip_id`*, `tool_name`*, `input_name`*, `comp_index` | Read the current value of a comp node input. |
| `set_fusion_expression` | `clip_id`*, `tool_name`*, `input_name`*, `expression`*, `comp_index` | Animate a comp parameter with an expression using 'time' in seconds (keyframes are not supported by the scripting API). Example: clamp((time-0.5)/1.0,0,1). |
| `connect_fusion_tools` | `clip_id`*, `source_tool`*, `dest_tool`*, `dest_input`, `comp_index` | Wire two nodes together, e.g. dest_input 'Input' (chain), 'Foreground'/'Background' (Merge layers). |
| `run_fusion_lua` | `clip_id`*, `lua_code`*, `comp_index` | Run a Lua snippet inside the comp (for things like adding Follower modifiers). Return values are discarded by Resolve. |

## Audio & Subtitles (3 tools)

| Tool | Parameters | Description |
|------|------------|-------------|
| `get_item_audio_mapping` | `clip_id`* | Inspect the audio channel mapping of a timeline clip (channels, tracks, mute state). |
| `get_media_audio_mapping` | `item_id`* | Inspect audio track/channel layout of a media pool item. |
| `insert_audio_at_playhead` | `media_path`*, `start_offset_samples`, `duration_samples`, `sample_rate` | Insert an audio file at the playhead on the selected Fairlight track (e.g. drop in SFX or a music bed). |

## Deliver & Render (16 tools)

| Tool | Parameters | Description |
|------|------------|-------------|
| `list_render_formats` | - | List render formats available in this Resolve install. |
| `list_render_codecs` | `format`* | List codecs available for a render format (e.g. mp4 -> H.264). |
| `set_render_format_codec` | `format`*, `codec`* | Select the render container format and codec. |
| `configure_render` | `target_directory`*, `filename`*, `width`, `height`, `frame_rate`, `quality`, `mark_in`, `mark_out`, `export_video`, `export_audio`, `replace_existing` | Set output directory, filename, resolution, frame rate, quality and optional In/Out range for the next render job. Omit mark_in/mark_out to render the whole timeline. |
| `add_render_job` | - | Queue the current timeline with current settings; returns a job id. |
| `start_rendering` | `job_ids`, `interactive` | Start rendering queued jobs (all, or specific ids). |
| `stop_rendering` | - | Stop any in-progress rendering. |
| `render_status` | - | Whether a render is currently running. |
| `get_render_job_status` | `job_id`* | Status + completion percentage of one queued/rendered job. |
| `wait_for_render_job` | `job_id`*, `timeout_s`, `poll_interval_s` | Poll a render job until it finishes or times out. |
| `list_render_jobs` | - | List all jobs currently in the render queue with statuses. |
| `delete_render_job` | `job_id`* | Remove one job from the render queue. |
| `clear_render_queue` | - | Empty the entire render queue. |
| `load_render_preset` | `preset_name`* | Load a saved render preset by name before configuring jobs. |
| `quick_export` | `preset_name`*, `target_directory`, `filename` | One-shot render of the active timeline via a Quick Export preset (e.g. H.264 social presets). |
| `export_frame_still` | `file_path`* | Export the frame at the playhead as an image file (png/jpg/tif/dpx/bmp). |

## Smart Ops (4 tools)

| Tool | Parameters | Description |
|------|------------|-------------|
| `stabilize_clip` | `clip_id`* | Stabilize shaky footage (analysis + smoothing, uses Color page stabilizer settings). |
| `smart_reframe_clip` | `clip_id`* | Auto-reframe a clip to the timeline aspect ratio using AI subject tracking (e.g. 16:9 footage to vertical). |
| `create_magic_mask` | `clip_id`*, `mode` | Create an AI Magic Mask on a clip to isolate people/objects for targeted grading or effects. |
| `regenerate_magic_mask` | `clip_id`* | Recompute a clip's Magic Mask after settings changed. |
