# DaVinci Resolve Architecture & UI Breakdown

## Table of Contents
1. [Resolve Overview](#resolve-overview)
2. [Core Application Architecture](#core-application-architecture)
3. [UI Layout & Workspaces](#ui-layout--workspaces)
4. [Timeline & Track System](#timeline--track-system)
5. [Color Grading System](#color-grading-system)
6. [Fusion & Effects](#fusion--effects)
7. [Audio System](#audio-system)
8. [Project Structure](#project-structure)
9. [Rendering & Export](#rendering--export)
10. [Python API Reference](#python-api-reference)

---

## Resolve Overview

### What is DaVinci Resolve?

DaVinci Resolve is a **professional non-linear video editor (NLE)** and **color grading suite** used in Hollywood and broadcast production. It consists of multiple interconnected systems:

```
┌──────────────────────────────────────────────────────────────┐
│                  DaVinci Resolve                              │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────────┐  │
│  │   Edit      │  │    Color     │  │    Fusion          │  │
│  │             │  │              │  │  (Effects/Motion)  │  │
│  │ - Timeline  │  │ - Nodes      │  │                    │  │
│  │ - Clips     │  │ - LUTs       │  │ - Compositing      │  │
│  │ - Effects   │  │ - Curves     │  │ - 3D Animation     │  │
│  │ - Trim      │  │ - Grades     │  │ - Text animation   │  │
│  │ - Sync      │  │ - Serial     │  │ - Keying           │  │
│  └─────────────┘  └──────────────┘  └────────────────────┘  │
│                                                               │
│  ┌──────────────┐  ┌────────────────┐  ┌─────────────────┐  │
│  │    Audio     │  │   Deliver      │  │   Media Pool    │  │
│  │              │  │  (Export)      │  │                 │  │
│  │ - Mixing     │  │ - Render       │  │ - Media files   │  │
│  │ - EQ         │  │ - Format       │  │ - Bins          │  │
│  │ - Sync       │  │ - Resolution   │  │ - Metadata      │  │
│  │ - Effects    │  │ - Codec        │  │ - Organization  │  │
│  └──────────────┘  └────────────────┘  └─────────────────┘  │
│                                                               │
├──────────────────────────────────────────────────────────────┤
│            Project Database (SQLite/PostgreSQL)              │
├──────────────────────────────────────────────────────────────┤
└──────────────────────────────────────────────────────────────┘
```

---

## Core Application Architecture

### 1. Project Structure

Every Resolve project is organized hierarchically:

```
Project
├── Timeline 1 (Master Timeline)
│   ├── V1 (Video Track 1)
│   │   ├── Clip 1
│   │   ├── Clip 2
│   │   └── ...
│   ├── V2 (Video Track 2)
│   ├── V3, V4... (Additional video tracks)
│   ├── A1 (Audio Track 1)
│   ├── A2 (Audio Track 2)
│   └── ... (Stereo, 5.1, 7.1 arrangements)
│
├── Timeline 2 (Secondary Timeline)
├── Timeline 3... (Additional timelines)
│
└── Media Pool
    ├── Bin 1
    │   ├── Media Clip 1
    │   ├── Media Clip 2
    │   └── Nested Bin 1
    ├── Bin 2
    └── ...
```

**Key Concept:** A **project** contains multiple **timelines**, each with multiple **tracks** (video and audio), and each track contains **clips**.

### 2. Python API Object Model

```python
# The object hierarchy in Resolve's Python API:

resolve
├── GetProjectManager()          → ProjectManager
│   ├── GetCurrentProject()      → Project
│   ├── CreateProject(name)      → Project
│   ├── LoadProject(path)        → Project
│   └── DeleteProject(name)      → bool
│
├── GetMediaStorage()            → MediaStorage
│   ├── AddMediaFolder(path)
│   └── GetMountedFolderPaths()
│
└── GetFusionCompByName(name)    → Fusion composition

Project
├── GetName()                    → str
├── SetName(name)                → bool
├── GetTimelines()               → [Timeline]
├── CreateTimeline(name)         → Timeline
├── GetCurrentTimeline()         → Timeline
├── SetCurrentTimeline(timeline) → bool
├── GetMediaPool()               → MediaPool
├── GetRenderQueue()             → RenderQueue
├── GetPageByName(name)          → Page (Edit, Color, etc.)
└── SaveProject()                → bool

Timeline
├── GetName()                    → str
├── SetName(name)                → bool
├── GetStartTimecode()           → str
├── GetTrackCount(type)          → int
├── GetClips()                   → [Clip]
├── GetVideoTrackByIndex(idx)    → Track
├── GetAudioTrackByIndex(idx)    → Track
├── InsertClip(clip, track, idx) → Clip
├── DeleteClip(clip)             → bool
└── Render(settings)             → bool

Clip
├── GetName()                    → str
├── SetName(name)                → bool
├── GetDuration()                → int (frames)
├── GetStart()                   → int (frames)
├── GetEnd()                     → int (frames)
├── GetMediaProperties()         → dict
├── GetColorGradeProperties()    → dict
├── SetColorGradeProperties(dict)→ bool
├── GetFusionCompByName(name)    → Fusion comp
└── AddFusionComp()              → Fusion comp
```

---

## UI Layout & Workspaces

### The Main Interface

DaVinci Resolve has **6 main workspaces**, each serving a different purpose:

```
┌──────────────────────────────────────────────────────────────────┐
│  File  Edit  View  Timeline  Color  Fusion  Audio  Deliver  Help │
└──────────────────────────────────────────────────────────────────┘
     │                                                              │
     │                    Workspace Tabs                            │
     │  ┌─────────┬────────┬───────┬────────┬──────┬──────────────┐│
     │  │ Edit    │ Color  │ Fusion│ Audio  │Del   │ Cut / Full  ││
     │  └─────────┴────────┴───────┴────────┴──────┴──────────────┘│
┌────────────────────────────────────────────────────────────────────┐
│                                                                    │
│  ┌──────────────┐                    ┌────────────────────────┐  │
│  │   Media      │                    │    Viewer/Canvas       │  │
│  │   Pool       │      Timeline       │  (Shows current frame) │  │
│  │              │    (Central)        │                        │  │
│  │  - Bins      │                    │  Playback controls:    │  │
│  │  - Clips     │      V1            │  Play/Pause/Scrub      │  │
│  │  - Reels     │      V2            │                        │  │
│  │              │      A1            │                        │  │
│  │              │      A2            │                        │  │
│  │              │                    └────────────────────────┘  │
│  └──────────────┘                                                 │
│                                                                    │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │              Inspector / Properties Panel                │    │
│  │                                                           │    │
│  │  - Clip properties                                       │    │
│  │  - Timeline settings                                     │    │
│  │  - Effect parameters                                     │    │
│  │  - Color grading settings                                │    │
│  └──────────────────────────────────────────────────────────┘    │
└────────────────────────────────────────────────────────────────────┘
```

### Workspace 1: Edit

**Purpose:** The primary editing workspace where you assemble video, trim clips, and add basic effects.

**Main Components:**

```
Edit Workspace
│
├── Media Pool (Left Panel)
│   ├── Bins Dropdown
│   ├── Search/Filter Bar
│   ├── Bin Contents (draggable clips)
│   ├── View Mode Buttons (list/grid/detailed)
│   └── Metadata Panel
│
├── Timeline (Center)
│   ├── Track Headers (track options)
│   │   ├── Track visibility (eye icon)
│   │   ├── Track lock (lock icon)
│   │   ├── Audio/Video selector
│   │   ├── Mute button
│   │   └── Solo button
│   │
│   ├── Ruler (timecode ruler at top)
│   │   ├── Playhead (current position)
│   │   ├── In/Out markers
│   │   └── Snap points
│   │
│   └── Track Content
│       ├── Clips (colored blocks)
│       ├── Transitions (between clips)
│       ├── Effects (applied to clips)
│       ├── Gaps (empty spaces)
│       └── Keyframes (for effects)
│
├── Viewer (Right Panel)
│   ├── Timeline Viewer (main output)
│   │   ├── Video display
│   │   ├── Playback controls
│   │   │   ├── Play/Pause (Spacebar)
│   │   │   ├── Step forward/back (arrow keys)
│   │   │   ├── Go to in/out (I/O keys)
│   │   │   ├── Speed controller
│   │   │   └── Safe zones overlay toggle
│   │   │
│   │   └── Display options
│   │       ├── Resolution selector (1/2, 1/4, 1/8 for performance)
│   │       ├── LUT selector (for monitoring)
│   │       ├── Overlay (timecode, safe area, etc.)
│   │       └── Full screen button
│   │
│   └── Clip Viewer (secondary, for media pool)
│       ├── Source preview
│       ├── In/Out point markers
│       └── Clip info
│
└── Inspector / Properties (Bottom)
    ├── Clip Properties (when clip selected)
    │   ├── Rename
    │   ├── Duration
    │   ├── Color space
    │   ├── Frame rate
    │   ├── Resolution
    │   └── Reel name
    │
    ├── Timeline Properties (when timeline selected)
    │   ├── Resolution
    │   ├── Frame rate
    │   ├── Color space (DCI, Rec.709, etc.)
    │   └── Codec settings
    │
    └── Effect Controls (when effect selected)
        ├── Effect name
        ├── Keyframe controls
        ├── Parameter sliders
        ├── Opacity/blend mode
        └── Enable/disable toggle
```

**Key Edit Operations:**

```
Clip Editing:
- Drag clips from Media Pool to Timeline
- Trim clips (drag edges or use in/out markers)
- Slip (move clip content without moving timing)
- Slide (move clip timing without changing content)
- Ripple delete (remove and close gap)
- Overwrite (replace clip with new one)

Track Operations:
- Right-click track header → Rename, Delete, Add Track
- Lock/unlock tracks (prevents accidental changes)
- Mute/Solo tracks (for organization)
- Adjust track height (drag track header border)

Playback:
- Play/Pause (spacebar)
- Frame step (arrow keys)
- Jump to playhead (click on ruler)
- Set in/out points (I and O keys)
```

### Workspace 2: Color

**Purpose:** Advanced color grading and correction using node-based interface.

**Main Components:**

```
Color Workspace
│
├── Media Pool (Left, smaller)
│   └── Clips from timeline (for quick navigation)
│
├── Node Graph Editor (Center)
│   │
│   ├── Node Canvas
│   │   ├── Input Node (source clip)
│   │   ├── Grade Nodes (color adjustments)
│   │   ├── Effect Nodes (secondary effects)
│   │   ├── Output Node (final grade)
│   │   │
│   │   └── Connections (bezier curves connecting nodes)
│   │
│   ├── Controls Above Canvas
│   │   ├── Undo/Redo buttons
│   │   ├── Node add button (creates new node)
│   │   ├── Parallel nodes button (creates copy for comparison)
│   │   ├── Zoom controls
│   │   └── Fit to screen button
│   │
│   └── Timeline Strip Below
│       └── Clips with current grade applied (for preview)
│
├── Color Adjustment Panels (Right)
│   │
│   ├── Node Type Selector
│   │   ├── Serial Node (primary color correction)
│   │   ├── Parallel Node (secondary/targeted corrections)
│   │   ├── Effect Nodes (Blur, Sharpen, etc.)
│   │   └── Fusion Comp Node
│   │
│   ├── Primary Controls (for Serial nodes)
│   │   ├── Wheels
│   │   │   ├── Lift Wheel (shadows)
│   │   │   ├── Gamma Wheel (midtones)
│   │   │   └── Gain Wheel (highlights)
│   │   │
│   │   ├── Curves
│   │   │   ├── RGB Master Curve
│   │   │   ├── Red Channel Curve
│   │   │   ├── Green Channel Curve
│   │   │   └── Blue Channel Curve
│   │   │
│   │   ├── Hue Saturation Lightness (HSL)
│   │   │   ├── Global controls
│   │   │   └── Per-color controls (Reds, Yellows, Greens, etc.)
│   │   │
│   │   ├── Offset Lift Gain
│   │   │   ├── Separate sliders for RGB
│   │   │   └── Numeric input fields
│   │   │
│   │   ├── Color Range Selector (for targeted correction)
│   │   │   ├── Range preview
│   │   │   ├── Qualifier tools
│   │   │   └── Invert selection toggle
│   │   │
│   │   └── Node Settings
│   │       ├── Enable/disable toggle
│   │       ├── Mix amount (opacity)
│   │       ├── Color space selector
│   │       └── Output type (DRT, custom)
│   │
│   ├── LUT Tools (For grading/monitoring)
│   │   ├── LUT selector dropdown
│   │   ├── LUT intensity slider
│   │   ├── LUT list (installed LUTs)
│   │   └── Export LUT button
│   │
│   ├── Scopes (Analysis tools)
│   │   ├── Waveform monitor
│   │   ├── Histogram
│   │   ├── Vectorscope
│   │   └── Parade (RGB parade)
│   │
│   └── Gallery (Grade presets)
│       ├── Default grades
│       ├── Custom grades (save/load)
│       ├── Grade thumbnail view
│       └── Compare grades side-by-side
│
└── Clip / Timeline Viewer (Bottom)
    ├── Real-time grade preview
    ├── Before/After toggle
    └── Playback controls
```

**Color Grading Concepts:**

```
Node Structure:
┌─────────────┐     ┌──────────────┐     ┌──────────────┐     ┌────────────┐
│Input Clip   │────▶│ Serial Node  │────▶│Parallel Node │────▶│Output Node │
└─────────────┘     │ (Primary)    │     │(Secondary)   │     └────────────┘
                    └──────────────┘     └──────────────┘

Serial Node: Linear color corrections applied to the entire image
Parallel Node: Masks allow selective color correction (ex: just skin tones)

Key Adjustment Types:

1. Lift/Gamma/Gain (Legacy, still powerful)
   - Lift: Raises all shadows equally (affects blacks)
   - Gamma: Adjusts midtone brightness
   - Gain: Boosts highlights
   
2. Curves (Modern, precise control)
   - Input (X axis) vs Output (Y axis)
   - Dragging curve changes tonal mapping
   - Multiple points allow complex adjustments
   
3. HSL (Hue, Saturation, Lightness)
   - Target specific color ranges
   - Adjust color, vividness, brightness independently
   
4. LUT (Look-Up Table)
   - Pre-made color grades
   - Applied as transformation
   - Common: Rec.709 (broadcast), DCI P3 (cinema), ARRI (cameras)

Workflow Example:
1. Add Serial node → primary correction (white balance, exposure)
2. Add Parallel node → secondary correction (just red channel for skin)
3. Add Parallel node → vignette effect
4. Add LUT → final creative look
5. Export final grade or save to library
```

### Workspace 3: Fusion

**Purpose:** Motion graphics, compositing, VFX, and 3D animation.

**Main Components:**

```
Fusion Workspace
│
├── Fusion Composition Editor (Center)
│   │
│   ├── Node Canvas
│   │   ├── Media In Node (source footage)
│   │   ├── Processing Nodes
│   │   │   ├── Merge/Composite nodes
│   │   │   ├── Transform nodes (Resize, Rotate)
│   │   │   ├── Effect nodes (Blur, Sharpen, etc.)
│   │   │   ├── Text nodes
│   │   │   ├── 3D nodes (Camera, Lighting, Objects)
│   │   │   └── Keying nodes (Green screen removal)
│   │   │
│   │   ├── Connections (orange bezier curves)
│   │   └── Media Out Node (composition output)
│   │
│   └── Timeline (for keyframe animation)
│       ├── Frame ruler
│       ├── Keyframe editor
│       ├── Node animation tracks
│       └── Bezier spline editor
│
├── Node Library (Right)
│   ├── Scenes
│   ├── Tools folder
│   │   ├── Color
│   │   ├── Composite
│   │   ├── Transform
│   │   ├── Text
│   │   ├── 3D
│   │   ├── I/O
│   │   └── Utils
│   │
│   └── Search/Add button
│
├── Viewer (Right side)
│   ├── 3D viewport (for 3D compositions)
│   ├── 2D preview
│   ├── Playback controls
│   └── Resolution selector
│
└── Inspector (Bottom)
    ├── Node parameters
    ├── Keyframe editor
    ├── Animation controls
    └── Property sliders
```

**Key Fusion Operations:**

```
Composition Building:
1. Add MediaIn node (source footage)
2. Add processing nodes (effects, transforms, etc.)
3. Connect nodes (drag outputs to inputs)
4. Fine-tune parameters via Inspector
5. Add MediaOut node (final composition output)
6. Create keyframes for animation
7. Render composition

Common Fusion Tasks:
- Title animations (Text node + transforms)
- Lower thirds (multi-layer compositing)
- Chroma keying (green screen removal)
- Color correction (via nodes)
- 3D scene composition
- VFX (particle systems, tracking)
- Rotoscoping (frame-by-frame masking)
```

### Workspace 4: Audio

**Purpose:** Audio mixing, EQ, effects, and synchronization.

**Main Components:**

```
Audio Workspace
│
├── Audio Mixer (Left/Center)
│   │
│   ├── Track Channels
│   │   ├── Audio track for each timeline track
│   │   ├── Master channel (main output)
│   │   │
│   │   └── Channel Controls (for each)
│   │       ├── Fader (volume slider)
│   │       ├── Pan knob (stereo positioning)
│   │       ├── Mute button
│   │       ├── Solo button
│   │       ├── Record button
│   │       ├── Input selector (if recording)
│   │       ├── Output routing
│   │       └── Meter display (VU meter)
│   │
│   ├── Master Channel
│   │   ├── Main fader
│   │   ├── Limiter (prevents clipping)
│   │   └── Output meter
│   │
│   └── Automation Lane
│       ├── Volume automation
│       ├── Pan automation
│       └── Keyframe controls
│
├── Audio Timeline (Center/Bottom)
│   │
│   ├── Audio Tracks
│   │   ├── Waveform display (visual audio)
│   │   ├── Audio clips (blocks of audio)
│   │   ├── Automation lanes (volume/pan curves)
│   │   └── Effects (applied to track)
│   │
│   └── Playhead & Rulers
│       └── Same as edit workspace
│
├── Effects & EQ Panel (Right)
│   │
│   ├── Track Effects
│   │   ├── Add effect button
│   │   ├── Equalizer (EQ)
│   │   │   ├── 3-band EQ (basic)
│   │   │   └── Parametric EQ (advanced)
│   │   │
│   │   ├── Compressor
│   │   │   ├── Threshold
│   │   │   ├── Ratio
│   │   │   ├── Attack/Release
│   │   │   └── Makeup gain
│   │   │
│   │   ├── Reverb
│   │   │   ├── Room size
│   │   │   ├── Decay time
│   │   │   ├── Wet/Dry mix
│   │   │   └── Pre-delay
│   │   │
│   │   └── Other Effects
│   │       ├── Delay
│   │       ├── Chorus
│   │       ├── De-esser
│   │       ├── Noise gate
│   │       └── Loudness meter
│   │
│   ├── Bus/Submix Routing
│   │   ├── Route track to bus
│   │   ├── Create submix
│   │   └── Master bus controls
│   │
│   └── Loudness Standards
│       ├── LUFS meter (Loudness Units)
│       ├── ITU R128 (broadcast standard)
│       ├── Atmos metadata
│       └── Dialog normalization
│
└── Video Reference (Right side)
    └── Show timeline video while mixing audio
```

**Audio Workflow:**

```
Basic Audio Mixing:
1. Import audio (attached to video or separate)
2. Set track levels (using faders)
3. Pan stereo elements
4. Add EQ to shape tone
5. Add compression for control
6. Add effects (reverb, delay)
7. Set loudness to standards (LUFS)
8. Render audio (audio stems)

Common Audio Tasks:
- Dialog normalization (speech levels)
- Music bed creation
- Sound effect placement
- Audio sync (match dialog to lips)
- Loudness compliance (broadcast standards)
- Surround sound mixing (5.1, 7.1)
- Atmos mixing (immersive audio)
```

### Workspace 5: Deliver (Export)

**Purpose:** Final rendering and export of projects.

**Main Components:**

```
Deliver Workspace
│
├── Render Queue (Left)
│   │
│   ├── Queue Items
│   │   ├── Render name
│   │   ├── Timeline to render
│   │   ├── Start/end frame
│   │   ├── Status (pending, rendering, complete)
│   │   └── Time remaining
│   │
│   ├── Control Buttons
│   │   ├── Add to render queue (+ button)
│   │   ├── Start render (play button)
│   │   ├── Stop render (stop button)
│   │   ├── Delete item
│   │   └── Toggle GPU acceleration
│   │
│   └── Queue Settings
│       ├── Render directory
│       ├── Parallel processing toggle
│       └── GPU utilization
│
├── Render Settings (Center/Right)
│   │
│   ├── Timeline Selection
│   │   └── Which timeline to render
│   │
│   ├── Format Settings
│   │   ├── Resolution
│   │   │   ├── 1080p (1920x1080)
│   │   │   ├── 4K DCI (4096x2160)
│   │   │   ├── 4K UHD (3840x2160)
│   │   │   ├── Custom resolution
│   │   │   └── Aspect ratio
│   │   │
│   │   ├── Frame Rate
│   │   │   ├── 23.98 fps (cinema)
│   │   │   ├── 24 fps (cinema standard)
│   │   │   ├── 29.97 fps (NTSC video)
│   │   │   ├── 30 fps (video)
│   │   │   ├── 50 fps (PAL)
│   │   │   ├── 59.94 fps
│   │   │   └── 60 fps
│   │   │
│   │   ├── Color Space
│   │   │   ├── Rec.709 (HD broadcast)
│   │   │   ├── DCI P3 (digital cinema)
│   │   │   ├── Rec.2020 (UHD broadcast)
│   │   │   └── Linear/Log spaces
│   │   │
│   │   └── Pixel Format
│   │       ├── YUV 4:2:0 (broadcast standard)
│   │       ├── YUV 4:2:2 (professional)
│   │       ├── RGB 4:4:4 (highest quality)
│   │       └── Alpha channel options
│   │
│   ├── Codec Settings
│   │   ├── Codec Selection
│   │   │   ├── ProRes (for editing)
│   │   │   ├── DNxHD (Avid compatibility)
│   │   │   ├── H.264 (web/streaming)
│   │   │   ├── H.265/HEVC (modern compression)
│   │   │   └── DCI Interop (cinema mastering)
│   │   │
│   │   ├── Bitrate
│   │   │   ├── Quality slider (variable bitrate)
│   │   │   ├── Target bitrate (Mbps)
│   │   │   └── Profile selection (baseline, main, high)
│   │   │
│   │   └── Speed/Quality Tradeoff
│   │       ├── Slower (more compression)
│   │       ├── Faster (less compression)
│   │       └── Hardware acceleration toggle
│   │
│   ├── Audio Settings
│   │   ├── Audio codec
│   │   │   ├── AAC (lossy, small files)
│   │   │   ├── PCM (lossless, large files)
│   │   │   ├── AC3 (5.1 surround)
│   │   │   └── Dolby Digital Plus
│   │   │
│   │   ├── Sample rate
│   │   │   ├── 48 kHz (broadcast/film standard)
│   │   │   ├── 44.1 kHz (CD quality)
│   │   │   └── 96 kHz (high resolution)
│   │   │
│   │   └── Channels
│   │       ├── Mono (1.0)
│   │       ├── Stereo (2.0)
│   │       ├── 5.1 Surround
│   │       └── 7.1 Surround
│   │
│   ├── Range Settings
│   │   ├── Entire timeline
│   │   ├── In to Out (specific range)
│   │   ├── Custom frame range
│   │   └── Selected clips only
│   │
│   ├── Color Management
│   │   ├── Apply LUT (viewing LUT)
│   │   ├── Color space conversion
│   │   └── DRT (Display Rendering Transform)
│   │
│   ├── Processing
│   │   ├── Effects enabled toggle
│   │   ├── Color grading enabled toggle
│   │   ├── Audio mixing enabled toggle
│   │   └── Resize filter (for downscaling)
│   │
│   └── File Settings
│       ├── Output filename
│       ├── Output directory
│       ├── Naming convention (variables)
│       │   └── [seq], [timecode], [resolution]
│       └── Overwrite existing toggle
│
└── Preview Window (Bottom)
    ├── Render preview (first frame)
    ├── File size estimate
    ├── Render time estimate
    └── Detailed output info
```

**Render Workflow:**

```
Step 1: Configure Format
- Select resolution (1080p, 4K, etc.)
- Choose frame rate
- Select color space (Rec.709, DCI P3)

Step 2: Choose Codec
- ProRes/DNxHD for editing/archival
- H.264/H.265 for web/streaming
- DCI Interop for cinema mastering

Step 3: Set Audio
- Codec (AAC, PCM, AC3)
- Sample rate (48kHz standard)
- Channels (stereo, surround, etc.)

Step 4: Output Settings
- Choose directory
- Set filename
- Enable/disable effects and color

Step 5: Render
- Click "Add to Render Queue"
- Configure parallel processing (speed up)
- Click "Start Render"
- Monitor progress

Step 6: Verify
- Check file for quality
- Verify loudness levels
- Confirm codec and resolution
```

---

## Timeline & Track System

### Timeline Anatomy

```
Timeline View (Detailed)
│
├── Track Headers (Left side)
│   └── For each track:
│       ├── Track Type Icon (V for video, A for audio)
│       ├── Track Number (V1, V2, A1, A2, etc.)
│       ├── Track Name (editable text field)
│       │
│       ├── Track Controls (Left to right)
│       │   ├── Eye Icon (show/hide track)
│       │   │   ├── Closed eye = track hidden
│       │   │   ├── Open eye = track visible
│       │   │   └── Click to toggle
│       │   │
│       │   ├── Lock Icon (lock track)
│       │   │   ├── Unlocked padlock = editable
│       │   │   ├── Locked padlock = no changes allowed
│       │   │   └── Click to toggle
│       │   │
│       │   ├── Mute Button
│       │   │   ├── Audio only (for audio tracks)
│       │   │   └── Click to toggle audio playback
│       │   │
│       │   ├── Solo Button
│       │   │   ├── Listen only to this track
│       │   │   └── Other tracks muted
│       │   │
│       │   └── Track Height Slider (resize track)
│       │       └── Drag down to expand or up to collapse
│       │
│       └── Context Menu (Right-click)
│           ├── Rename track
│           ├── Delete track
│           ├── Add new track
│           ├── Track output routing
│           └── Track color
│
├── Ruler (Top of timeline)
│   │
│   ├── Timecode Display
│   │   └── Current playhead position (HH:MM:SS:FF)
│   │
│   ├── Timecode Ruler
│   │   ├── Major tick marks (every 1 second)
│   │   ├── Minor tick marks (every frame)
│   │   ├── Timecode numbers (every 5-10 seconds)
│   │   └── Click to jump to position
│   │
│   ├── Playhead (Red vertical line)
│   │   ├── Shows current playback position
│   │   ├── Draggable to scrub through timeline
│   │   ├── Color changes based on playback state
│   │   │   ├── Red = stopped
│   │   │   ├── Green = playing
│   │   │   └── Yellow = paused
│   │   └── Double-click playhead → Current time dialog
│   │
│   ├── In Point (Green triangle marker)
│   │   ├── Marks start of selected range
│   │   ├── Used for render/export range
│   │   ├── Set with I key
│   │   └── Drag to reposition
│   │
│   ├── Out Point (Red triangle marker)
│   │   ├── Marks end of selected range
│   │   ├── Used for render/export range
│   │   ├── Set with O key
│   │   └── Drag to reposition
│   │
│   └── Zoom Controls
│       ├── Zoom In/Out buttons
│       ├── Fit to window button
│       ├── Zoom level percentage
│       └── Scroll wheel zoom
│
├── Track Content Area
│   │
│   ├── Clips (rectangular blocks)
│   │   │
│   │   └── For each clip:
│   │       ├── Clip appearance
│   │       │   ├── Color coded (by media type)
│   │       │   ├── Name displayed over clip
│   │       │   ├── Duration shown
│   │       │   └── Thumbnail (preview image)
│   │       │
│   │       ├── Clip Handles (edges)
│   │       │   ├── Left handle: Drag to trim start
│   │       │   ├── Right handle: Drag to trim end
│   │       │   ├── Middle: Drag to move entire clip
│   │       │   └── Handle color indicates state
│   │       │       ├── Yellow = ready to trim
│   │       │       ├── White = trimmed region
│   │       │       └── Gray = disabled/locked
│   │       │
│   │       ├── Right-click Context Menu
│   │       │   ├── Rename
│   │       │   ├── Delete
│   │       │   ├── Trim
│   │       │   ├── Slip (scroll content)
│   │       │   ├── Speed
│   │       │   ├── Add effect
│   │       │   ├── Copy/Paste
│   │       │   ├── Select clip
│   │       │   ├── Apply grade
│   │       │   └── Link/Unlink audio
│   │       │
│   │       ├── Clip Overlay Information
│   │       │   ├── Source timecode
│   │       │   ├── Reel name
│   │       │   ├── Speed indicator (if sped up/slowed down)
│   │       │   └── Volume level (audio clips)
│   │       │
│   │       └── Clip Inspector (when selected)
│   │           ├── Name and duration
│   │           ├── Media properties
│   │           ├── Color space
│   │           ├── Frame rate
│   │           ├── Resolution
│   │           ├── Start/end times
│   │           ├── Applied effects list
│   │           └── In-line parameters
│   │
│   ├── Transitions (small icons at clip edges)
│   │   │
│   │   └── For each transition:
│   │       ├── Visual icon
│   │       ├── Transition type (cut, fade, dissolve, etc.)
│   │       ├── Duration
│   │       ├── Drag edges to adjust duration
│   │       ├── Double-click to edit settings
│   │       └── Right-click for options
│   │           ├── Delete
│   │           ├── Duration
│   │           ├── Alignment (center on cut, etc.)
│   │           └── Effect settings
│   │
│   ├── Effects (small icons on clips)
│   │   │
│   │   └── For each effect:
│   │       ├── Visual icon showing effect type
│   │       ├── Effect name (tooltip)
│   │       ├── Enable/disable toggle
│   │       ├── Right-click for editing
│   │       └── Parameters in inspector
│   │
│   ├── Gaps (empty space between clips)
│   │   ├── Click to insert clip
│   │   ├── Used for pacing/rhythm
│   │   └── Can be used as placeholders
│   │
│   └── Keyframes (small diamonds on clips)
│       ├── Indicate animated parameters
│       ├── Red = keyframe selected
│       ├── Gray = keyframe not selected
│       ├── Double-click to edit
│       ├── Right-click for timing options
│       └── Bezier handles for animation curves
│
└── Scrollbars & Navigation
    ├── Horizontal scrollbar (timeline navigation)
    ├── Vertical scrollbar (track navigation)
    ├── Zoom slider (horizontal)
    └── Hand tool (click and drag to pan)
```

### Track Types

```
Video Tracks (V1, V2, V3, ...)
├── Purpose: Hold video clips
├── Stacking: V1 is bottom, higher numbers stack on top
├── Opacity: Each track has opacity slider
├── Blend Mode: How track composites with below
│   ├── Normal (opaque, hides below)
│   ├── Add (brightening blend)
│   ├── Multiply (darkening blend)
│   ├── Screen (inverse multiply)
│   ├── Overlay (combines multiply and screen)
│   └── ... many others
│
├── Nesting Depth: Can be unlimited
└── Use Case: Multiple video layers for effects

Audio Tracks (A1, A2, A3... or L/R stereo pairs)
├── Purpose: Hold audio clips
├── Channel Config:
│   ├── Mono (single channel)
│   ├── Stereo (L/R pair)
│   ├── 5.1 Surround (6 channels)
│   ├── 7.1 Surround (8 channels)
│   └── Atmos (object-based)
│
├── Mixing: Faders control volume
├── Pan: Stereo positioning
└── Use Case: Dialog, music, sound effects, beds

Stereo Pair (Linked Audio)
├── Two audio tracks linked
├── Move together when selected
├── Fader controls both channels
└── Pan affects stereo field
```

---

## Color Grading System

### Node-Based Architecture

```
Color Grading Flow
│
├── Input Clip
│   └── Footage from timeline
│
├── Serial Node (Primary Color Correction)
│   │
│   ├── Purpose: Linear color adjustments
│   ├── Serial means: operates on entire image sequentially
│   │
│   ├── Available Controls:
│   │   ├── Lift/Gamma/Gain wheels
│   │   ├── RGB curves
│   │   ├── HSL wheels
│   │   ├── Color range selector
│   │   ├── Scopes (waveform, histogram)
│   │   ├── LUT selector
│   │   ├── DRT (Display Rendering Transform)
│   │   └── Mix slider (opacity of correction)
│   │
│   └── Output → to next node
│
├── Parallel Node 1 (Secondary/Targeted Correction)
│   │
│   ├── Purpose: Selective color adjustments
│   ├── Parallel means: All parallel paths evaluated separately
│   │
│   ├── Setup:
│   │   ├── Choose base (from prior node or original)
│   │   ├── Create mask/selection:
│   │   │   ├── Color range (hue range, saturation range)
│   │   │   ├── Luminance range (shadows, midtones, highlights)
│   │   │   ├── Spatial mask (manually painted)
│   │   │   ├── Qualifier tool (click color to isolate)
│   │   │   └── Invert selection toggle
│   │   │
│   │   └── Apply corrections only to masked area
│   │
│   ├── Common Uses:
│   │   ├── Skin tone correction (select reds/yellows)
│   │   ├── Sky correction (select blues)
│   │   ├── Vignette (select outer areas)
│   │   ├── Selective brightness boost
│   │   └── Isolate one color channel
│   │
│   └── Output → merged with other parallels
│
├── Parallel Node 2 (Second Secondary)
│   └── ...same as Parallel Node 1
│
├── Additional Nodes
│   ├── Effect Nodes (Blur, Sharpen, Despill)
│   ├── Fusion Composition Node
│   ├── Custom Color Wheels
│   └── Serial Node 2 (final serial adjustment)
│
└── Output Node
    └── Final graded clip
```

### Adjustment Types Explained

```
1. WHEELS (Lift/Gamma/Gain)
   ┌─────────────────────┐
   │   Gamma (Midtones)  │  ◯ (rotary wheel)
   │        └─ Adjust middle brightness
   │
   │   Lift (Shadows)    │  ◯ (rotary wheel)
   │        └─ Raise black point (less dark blacks)
   │
   │   Gain (Highlights) │  ◯ (rotary wheel)
   │        └─ Boost bright areas
   │
   └─────────────────────┘
   
   How to use:
   - Click on wheel
   - Drag outward (increase) or inward (decrease)
   - Or click on color ring to shift hue
   - Radius = saturation, angle = hue

2. CURVES (Advanced Control)
   
   Vertical Axis = Output Brightness
   Horizontal Axis = Input Brightness
   
   Example Curve:
   ┌──────────────────┐
   │      ╱          │ Lift shadows (drag point up)
   │     ╱   ╲       │ Reduce highlights (drag point down)
   │    ╱     ╲      │ Result: more contrast
   │   ╱       ╲     │
   │__╱_________╲____|
   
   S-Curve (High Contrast):
   ┌──────────────────┐
   │        ╱╲        │ Shadows darker, highlights brighter
   │       ╱  ╲       │ "Punchy" look
   │      ╱    ╲      │
   │_____╱______╲_____|

3. HSL (Hue, Saturation, Lightness)
   
   ├─ Hue: Shift color
   │   └─ Wheel from -180° to +180°
   │
   ├─ Saturation: Color intensity
   │   └─ Slider from -100% (grayscale) to +100% (vivid)
   │
   └─ Lightness: Brightness
       └─ Slider from -100% (black) to +100% (white)
   
   Can adjust:
   - All colors at once (Master)
   - Per color range (Reds, Oranges, Yellows, Greens, Cyans, Blues, Magentas)
   
   Example:
   - Reduce red saturation by -20 (less saturated reds/skin tones)
   - Increase blue lightness by +10 (brighter sky)
   - Shift yellow hue by -5 (shift yellows toward orange)

4. OFFSET/LIFT/GAIN (Channel-Specific)
   
   Available per channel (Red, Green, Blue):
   - Offset (add constant value to all brightness)
   - Lift (raise blacks specifically)
   - Gain (boost highlights specifically)
   
   Use: Fine-tuning individual color channels

5. LUT (Look-Up Table)
   
   Preset color grades that instantly transform image:
   - ARRI/Alexa LUTs (camera native looks)
   - Kodak/Film emulation (vintage film look)
   - Studio standard LUTs (broadcast compliance)
   - Creative LUTs (stylized looks)
   
   Types:
   - 1D LUT (input brightness → output brightness)
   - 3D LUT (full color transformation)
   
   Can combine LUT + manual adjustments

6. COLOR RANGE SELECTOR (Qualifier)
   
   Isolates specific color ranges:
   
   Hue Range:
   ├─ Select by clicking color in image
   ├─ Adjust angle (0-360°) for hue range
   └─ Adjust width for softness
   
   Saturation Range:
   └─ Only affect colors within saturation threshold
   
   Lightness Range:
   └─ Only affect brightness level (shadows, midtones, highlights)
   
   Invert Mask:
   └─ Flip selection (affect everything EXCEPT selected)
```

### Scopes Explained

```
1. WAVEFORM MONITOR
   
   What it shows: Brightness distribution across image
   
   ┌─────────────────────────────────────────┐
   │                                         │
   │         ■■■                             │ (Bright areas)
   │        ■■■■■                            │
   │       ■■■■■■■■■                         │
   │      ■■■■■■■■■■■                        │
   │____■■■■■■■■■■■■■■■_________________  │ 0 IRE (Black)
   │     (Shows luminance 0-100%)
   └─────────────────────────────────────────┘
   
   Use:
   - Check exposure (nothing clipped)
   - Compare image brightness across frame
   - Ensure adequate contrast

2. HISTOGRAM
   
   What it shows: Distribution of brightness levels
   
   ┌─────────────────────────────┐
   │     ╱╲      ╱╲             │ Bright (right)
   │    ╱  ╲────╱  ╲            │
   │   ╱              ╲          │
   │__╱________________╲________|
   │ 0                       255
   │ (Dark)    Mid      (Bright)
   │
   Use:
   - Prevent clipping (don't touch edges)
   - Analyze tonal distribution
   - Balance light and dark

3. VECTORSCOPE
   
   What it shows: Color distribution (hue and saturation)
   
   ┌───────────────────────────┐
   │      ▲ (Blue)            │
   │      │                   │
   │◄─────●──────────► (Red)  │
   │      │                   │
   │      ▼ (Yellow)          │
   │                          │
   │ Distance from center     │
   │ = saturation             │
   │ Angle = hue              │
   └───────────────────────────┘
   
   Use:
   - Check skin tone placement (should be in red/orange area)
   - Ensure color balance
   - Diagnose color casts

4. PARADE (RGB Parade)
   
   What it shows: Red, Green, Blue channels separately
   
   ┌─────────────────────────────────┐
   │ Red:   ╱╲╲╲╲╲╲               │
   │ Green: ╱╲╲╲╲╱╲              │
   │ Blue:  ╱╲╱╱╱╱╱              │
   │        (Each 0-255)
   └─────────────────────────────────┘
   
   Use:
   - Balance RGB channels
   - Diagnose color casts
   - Ensure levels match
```

---

## Fusion & Effects

### Fusion Node Types

```
MEDIA NODES
├─ MediaIn (source footage)
├─ MediaOut (output composition)
└─ TransformMask (for masking)

COMPOSITING NODES
├─ Merge (layer on top of another)
│   ├── Normal (opaque)
│   ├── Multiply (darken)
│   ├── Screen (brighten)
│   ├── Overlay (complex blend)
│   └── ... 50+ blend modes
│
├─ Background (fill with color/image)
├─ Blur (Gaussian, Defocus, Motion Blur)
├─ Sharpen (Unsharp Mask)
├─ ColorCorrection (basic color controls)
└─ Effects (Bloom, Glow, etc.)

TRANSFORM NODES
├─ Transform (Position, Scale, Rotation)
├─ Resize (change canvas size)
├─ Crop (trim image)
├─ CornerPin (perspective distortion)
└─ Tracker (track motion in footage)

TEXT NODES
├─ Text (typography)
├─ TextPlus (advanced text)
└─ StyledText (formatted text with effects)

KEYING NODES
├─ Chroma Keyer (green/blue screen removal)
├─ Luma Keyer (brightness-based keying)
├─ Primatte Keyer (advanced keying)
├─ Ultra Keyer (multi-purpose keyer)
└─ Despill (remove color spill)

3D NODES
├─ Camera3D (perspective camera)
├─ Light3D (lighting for 3D elements)
├─ Cube3D (3D geometric objects)
├─ Sphere3D (3D sphere)
└─ CustomObject3D (import 3D models)

I/O NODES
├─ StereoRenderer (3D to 2D rendering)
├─ ImageKernel (custom image processing)
└─ ExternalInput (import from external tool)

UTILITY NODES
├─ ViewerNode (preview node)
├─ Reroute (connection management)
├─ Expression (math operations)
└─ Probe (debugging/analysis)
```

### Common Fusion Workflows

```
1. SIMPLE TITLE/LOWER THIRD
   
   MediaIn → TextPlus → Merge → ViewerNode → MediaOut
   
   Steps:
   - MediaIn: Load video footage
   - TextPlus: Create title text with font, size, color
   - Merge: Composite text over video
   - ViewerNode: Preview result
   - MediaOut: Output final composition

2. CHROMA KEY (Green Screen)
   
   MediaIn1 (footage) → ChromaKeyer → Merge → MediaOut
                   ↓                    ↑
   MediaIn2 (background) ──────────────┘
   
   Steps:
   - Load keyed footage into ChromaKeyer
   - Load background footage into second MediaIn
   - ChromaKeyer removes green, creates alpha
   - Merge composites over background
   - Output final composite

3. MOTION GRAPHICS
   
   MediaIn → Transform → Text → Merge → MediaOut
      ↑                    ↑
      └─ Add keyframes for animation
      
   Steps:
   - Create Transform node with keyframes
   - Position, scale, rotate over time
   - Add animated text with entrance/exit
   - Merge all layers
   - Output timeline with animation

4. VFX/COLOR CORRECTION
   
   MediaIn → ColorCorrection → Effects → ViewerNode → MediaOut
   
   Steps:
   - Add ColorCorrection for exposure/levels
   - Apply visual effects (Blur, Glow, etc.)
   - Preview changes
   - Export as new clip or grade

5. 3D SCENE
   
   MediaIn ──→ Merge ──→ ViewerNode ──→ MediaOut
     ↑           ↑
   Sphere3D   Light3D
   Camera3D
   
   Steps:
   - Create 3D geometry (Sphere3D)
   - Add lighting (Light3D)
   - Position with Camera3D
   - Composite over background
   - Render to 2D output
```

---

## Audio System

### Audio Track Architecture

```
Audio Signal Flow
│
├── Input Sources
│   ├── Recorded audio on timeline
│   ├── Live input (during recording)
│   └── External audio files
│
├── Per-Track Processing
│   │
│   ├── Input Fader (Volume)
│   │   └── -∞ (silent) to +6dB (10% boost)
│   │
│   ├── Track Inputs
│   │   ├── Audio from timeline clips
│   │   └── Sidechain input (for side-chain effects)
│   │
│   └── Track Insert Effects (Processing)
│       ├── Equalizer (tone shaping)
│       ├── Compressor (dynamic range)
│       ├── Reverb (space/depth)
│       ├── Delay (timing effects)
│       ├── Gate (noise reduction)
│       └── Saturation (harmonic enhancement)
│
├── Automation Lanes (Parameter changes over time)
│   ├── Volume automation (fader curve)
│   ├── Pan automation (stereo position curve)
│   └── Effect parameter automation
│
├── Track Output
│   ├── Output fader (final track level)
│   ├── Pan knob (stereo positioning)
│   ├── Output routing
│   │   ├── Master (default)
│   │   └── Submix/Bus
│   │
│   └── Output meter (VU meter display)
│
├── Master Channel
│   │
│   ├── Input (from all tracks)
│   ├── Master Insert Effects
│   │   └── Limiter (prevents clipping)
│   ├── Output Fader
│   └── Output Metering
│       ├── Peak meter (maximum level)
│       └── LUFS meter (perceived loudness)
│
└── Output
    ├── Audio interface output
    ├── Monitoring speakers
    └── Rendered audio file
```

### Mixing Concepts

```
FADERS (Volume Control)
├─ Measured in dB (decibels)
├─ 0 dB = unity gain (no change)
├─ -6 dB = 50% volume (quieter)
├─ +6 dB = 200% volume (louder)
├─ -∞ dB = silent (muted)
│
└─ Mixing workflow:
   1. Set all faders to -6dB (leave headroom)
   2. Raise dialog/music to appropriate levels
   3. Adjust remaining elements
   4. Keep peaks below 0dB (prevent clipping)

PAN (Stereo Positioning)
├─ L (left), C (center), R (right)
├─ -100 = hard left
├─ 0 = center
├─ +100 = hard right
│
└─ Use for:
   - Dialog center
   - Music spread left/right
   - SFX placement
   - Stereo imaging

EQUALIZATION (EQ)
├─ Types:
│   ├─ Shelving (boost/cut high/low frequencies)
│   ├─ Peaking (boost/cut specific frequency)
│   └─ Notch (cut narrow frequency for noise removal)
│
├─ Parameters:
│   ├─ Frequency (100 Hz to 20 kHz)
│   ├─ Gain (boost or cut amount)
│   └─ Q (width/sharpness)
│
└─ Common uses:
   ├─ High-pass filter (remove rumble below 80 Hz)
   ├─ Dialog clarification (boost 2-4 kHz)
   ├─ Presence peak (5-10 kHz)
   └─ De-esser (reduce harsh sibilance)

COMPRESSION (Dynamic Control)
├─ Reduces volume when it gets too loud
│
├─ Parameters:
│   ├─ Threshold (level above which compression starts)
│   ├─ Ratio (how much reduction, 4:1 = 4dB down for 1dB over)
│   ├─ Attack (how fast compression engages)
│   ├─ Release (how fast compression disengages)
│   └─ Makeup Gain (compensate for reduction)
│
└─ Uses:
   ├─ Dialog leveling (keep speech consistent)
   ├─ Vocals (add punchiness)
   ├─ Bass (control dynamics)
   └─ Overall control (master bus compression)

REVERB (Space/Ambience)
├─ Parameters:
│   ├─ Room Size (reverb decay time, 0.1-10 seconds)
│   ├─ Pre-delay (time before reverb tail)
│   ├─ Damping (frequency loss in decay)
│   └─ Wet/Dry (balance of effect vs. original)
│
└─ Use for:
   ├─ Adding space/dimension
   ├─ Matching room acoustic
   ├─ Creative effects
   └─ Dialog in rooms

LOUDNESS STANDARDS (Broadcast Compliance)
├─ LUFS (Loudness Units relative to Full Scale)
│   ├─ Measures perceived loudness
│   ├─ Dialog: -23 LUFS (broadcast standard)
│   ├─ Music: -14 LUFS (typical)
│   └─ Overall: -16 to -18 LUFS (target)
│
├─ Regulations:
│   ├─ ITU-R BS.1770 (broadcast standard)
│   ├─ EBU R128 (European)
│   ├─ ATSC A/85 (North American)
│   └─ Apple/Netflix (streaming platforms)
│
└─ Workflow:
   1. Mix at comfortable level
   2. Use loudness meter to check LUFS
   3. Use limiter to catch peaks
   4. Render and verify final loudness
```

---

## Project Structure

### File Organization

```
Project Folder Structure
│
├── Project Database (.drp file)
│   └── Metadata, timelines, effects, grades stored
│
├── Cache Folders
│   ├── Optimized Media
│   │   └── Proxy video for fast editing
│   ├── Generated Optimized Media
│   │   └── Generated proxies from original media
│   └── Fusion Comp Cache
│       └── Pre-rendered Fusion compositions
│
├── Media
│   ├── Original footage (links, not copies)
│   ├── Audio files
│   ├── Graphics/images
│   └── LUT files
│
├── Render Outputs
│   ├── Final exports
│   └── Intermediate renders
│
└── Backups
    └── Automatic project backups (optional)
```

### Media Pool Organization

```
Media Pool Structure
│
├── Smart Bins (Automatic)
│   ├── All Clips
│   ├── Video Clips
│   ├── Audio Clips
│   ├── Still Images
│   └── Fusion Compositions
│
├── Custom Bins (Manual)
│   ├── Bin 1 (e.g., "Interview Footage")
│   ├── Bin 2 (e.g., "B-Roll")
│   ├── Nested Bin (e.g., "B-Roll > Outdoors")
│   └── ...
│
└── Clips in Bins
    ├── Properties:
    │   ├── Filename
    │   ├── Reel name
    │   ├── Duration
    │   ├── Resolution
    │   ├── Frame rate
    │   ├── Color space
    │   ├── Timecode
    │   └── Custom metadata
    │
    └── Available Actions:
        ├── Link to timeline
        ├── Create proxy
        ├── Edit metadata
        ├── Relocate media
        ├── Consolidate (copy to project)
        └── Archive
```

---

## Rendering & Export

### Render Output Settings Deep Dive

```
RESOLUTION & DIMENSIONS
├─ Standard Formats:
│   ├─ 1080p (1920×1080) - HD, broadcast
│   ├─ 4K DCI (4096×2160) - cinema mastering
│   ├─ 4K UHD (3840×2160) - 4K streaming/broadcast
│   ├─ 2K DCI (2048×1080) - intermediate format
│   ├─ 720p (1280×720) - web/YouTube
│   ├─ 480p (848×480) - mobile
│   └─ Custom (any size)
│
├─ Aspect Ratios:
│   ├─ 16:9 (widescreen - most common)
│   ├─ 4:3 (legacy/broadcast)
│   ├─ 1:1 (square, Instagram)
│   ├─ 9:16 (vertical, TikTok)
│   ├─ 2.35:1 (anamorphic cinema)
│   └─ Custom
│
├─ Scaling Options:
│   ├─ Fit (letterbox/pillarbox)
│   ├─ Fill (crop to size)
│   ├─ Stretch (distort to fit)
│   └─ Zoom (pan around)

FRAME RATE
├─ Standard Rates:
│   ├─ 23.98 fps (NTSC cinema, 24p)
│   ├─ 24 fps (cinema standard)
│   ├─ 25 fps (PAL broadcast)
│   ├─ 29.97 fps (NTSC video, 30p)
│   ├─ 30 fps (video)
│   ├─ 50 fps (PAL high frame rate)
│   ├─ 59.94 fps (NTSC high frame rate)
│   └─ 60 fps (video high frame rate)
│
├─ High Frame Rates:
│   ├─ 120 fps (slow motion 5x @ 24fps)
│   ├─ 240 fps (extreme slow motion)
│   └─ Variable (custom rates)
│
└─ Remapping:
    ├─ Pulldown (23.98 → 29.97)
    ├─ Resampling (different timeline rate)
    └─ Interpolation (frame blending for slower rates)

COLOR SPACE & BIT DEPTH
├─ Output Color Spaces:
│   ├─ Rec.709 (HD broadcast standard)
│   ├─ DCI P3 (cinema standard)
│   ├─ Rec.2020 (UHD broadcast)
│   ├─ Linear (no gamma)
│   ├─ Log (RAW like appearance)
│   └─ Custom LUT
│
├─ Bit Depth:
│   ├─ 8-bit (256 levels per channel, most codecs)
│   ├─ 10-bit (1024 levels, professional codecs)
│   ├─ 12-bit (4096 levels, archive)
│   └─ 16-bit (65536 levels, maximum quality)
│
└─ Subsampling:
    ├─ 4:4:4 (full color, RGB or YUV)
    ├─ 4:2:2 (half horizontal chroma, professional standard)
    └─ 4:2:0 (half horizontal & vertical chroma, compressed)

CODEC SELECTION
├─ Container Formats:
│   ├─ MOV (QuickTime, industry standard)
│   ├─ MP4 (web, streaming)
│   ├─ MXF (broadcast archive)
│   ├─ AVI (legacy)
│   └─ Matroska (open format)
│
├─ Video Codecs:
│   ├─ ProRes (Apple's intermediate codec)
│   │   ├─ ProRes 422 (for editing)
│   │   ├─ ProRes 422 HQ (high quality)
│   │   ├─ ProRes 422 LT (light)
│   │   └─ ProRes 422 Proxy (low res)
│   │
│   ├─ DNxHD (Avid's intermediate codec)
│   │   ├─ 145 Mbps (720p)
│   │   ├─ 175 Mbps (1080p)
│   │   ├─ 220 Mbps (high quality)
│   │   └─ 350 Mbps (uncompressed like)
│   │
│   ├─ H.264 (MPEG-4 AVC)
│   │   ├─ Highest compression
│   │   ├─ Most compatibility (web, browsers)
│   │   └─ Use: YouTube, web, streaming
│   │
│   ├─ H.265 (HEVC)
│   │   ├─ ~50% better compression than H.264
│   │   ├─ Less compatibility (but growing)
│   │   └─ Use: Modern streaming, 4K
│   │
│   ├─ Uncompressed/PCM
│   │   ├─ Lossless, highest quality
│   │   ├─ Enormous file sizes
│   │   └─ Use: Archival, mastering
│   │
│   └─ DCI (Digital Cinema Interop)
│       ├─ 2K DCI / 4K DCI formats
│       ├─ Encrypted for cinema distribution
│       └─ Use: Cinema mastering

AUDIO CODEC & SETTINGS
├─ Audio Codecs:
│   ├─ PCM (Uncompressed, lossless)
│   │   ├─ Highest quality
│   │   └─ 1.4 MB/sec for 16-bit 48 kHz stereo
│   │
│   ├─ AAC (Lossy compression)
│   │   ├─ 128-256 kbps typical
│   │   └─ Use: YouTube, streaming
│   │
│   ├─ MP3 (Lossy compression)
│   │   ├─ Legacy format
│   │   └─ Use: Web archival
│   │
│   ├─ AC3 (Dolby Digital)
│   │   ├─ 192-640 kbps
│   │   └─ Use: Surround sound, Blu-ray
│   │
│   └─ FLAC (Free Lossless)
│       ├─ Compression without loss
│       └─ Use: Archival
│
├─ Sample Rate:
│   ├─ 44.1 kHz (CD quality)
│   ├─ 48 kHz (broadcast/film standard)
│   ├─ 96 kHz (high resolution)
│   └─ 192 kHz (extreme resolution)
│
└─ Channels:
    ├─ Mono (1.0)
    ├─ Stereo (2.0) - L/R
    ├─ Surround 5.1 (6 channels: L, C, R, SL, SR, LFE)
    ├─ Surround 7.1 (8 channels: adds BL, BR)
    └─ Atmos (object-based, spatial audio)
```

---

## Python API Reference

### Core Classes

```python
# Connection to Resolve
from DaVinciResolveScript import resolve

# Get the Resolve instance
resolve = resolve

# ProjectManager - Manage projects
pm = resolve.GetProjectManager()

# Current Project
project = pm.GetCurrentProject()

# Get all timelines
timelines = project.GetTimelines()

# Get current timeline
timeline = project.GetCurrentTimeline()

# Get timeline clips
clips = timeline.GetClips()

# Get specific clip
clip = clips[0]

# Get clip properties
clip_name = clip.GetName()
duration = clip.GetDuration()  # in frames
start = clip.GetStart()
end = clip.GetEnd()

# Set clip properties
clip.SetName("New Name")
clip.SetClipColor("Cyan")  # Color code

# Get track
video_track_1 = timeline.GetVideoTrackByIndex(1)

# Get track clips
track_clips = video_track_1.GetClips()

# Insert clip to timeline
video_track_1.InsertClip(clip, index)

# Delete clip
timeline.DeleteClip(clip)

# Get clip color grade
grade = clip.GetColorGradeProperties()

# Set color grade properties
clip.SetColorGradeProperties(grade_dict)

# Get Fusion composition for clip
fusion_comp = clip.AddFusionComp()

# Timeline rendering
render_settings = {
    "ExportVideo": True,
    "ExportAudio": True,
    "TargetDir": "/path/to/output",
    "CustomName": "export_name",
    "VideoFormat": "mov",
    "VideoCodec": "prores422hq"
}
success = timeline.Render(render_settings)
```

### Common Operations

```python
# List all projects
projects = pm.GetProjects()
for proj in projects:
    print(proj.GetName())

# Create new project
new_project = pm.CreateProject("New Project Name")

# Save current project
project.SaveProject()

# Get media pool
media_pool = project.GetMediaPool()

# Import media to media pool
media_pool.ImportMedia("/path/to/video.mp4")

# Create timeline
timeline = project.CreateTimeline("Timeline 1")

# Set timeline properties
timeline.SetTimecodeDisplayFormat("Timecode")

# Add video track
timeline.InsertTrack("video", 1)

# Add audio track
timeline.InsertTrack("audio", 1)

# Get track count
video_count = timeline.GetTrackCount("video")
audio_count = timeline.GetTrackCount("audio")

# Render project
render_job = {
    "TargetDir": "/output/path",
    "CustomName": "final_export",
    "ExportVideo": True,
    "VideoFormat": "mov",
    "VideoCodec": "h264",
    "OutputHeight": 1080,
    "OutputWidth": 1920
}
timeline.Render(render_job)
```

---

## Summary Reference

| Component | Purpose | Key Operations |
|-----------|---------|-----------------|
| **Edit** | Assemble video, trim, add effects | Drag clips, trim, add transitions |
| **Color** | Grade video using nodes | Add nodes, adjust colors, apply LUTs |
| **Fusion** | Motion graphics, VFX, compositing | Create compositions, add effects, animate |
| **Audio** | Mix audio, apply effects, balance levels | Adjust faders, add EQ, compression |
| **Deliver** | Export/render final video | Configure codec, resolution, bitrate |
| **Timeline** | Central editing workspace | Contains clips, transitions, keyframes |
| **Clips** | Individual video/audio segments | Trim, name, apply effects, grade |
| **Tracks** | Hold clips in organized lanes | Lock, mute, solo, adjust height |
| **Media Pool** | Organize imported media | Create bins, import, preview, link |
| **Nodes (Color)** | Color grading building blocks | Serial, parallel, effects nodes |
| **Scopes** | Analyze image properties | Waveform, histogram, vectorscope |

---

## For MCP Development

When building your MCP server, focus on these key Python API functions:

```python
# Essential for reading project
project.GetName()
project.GetTimelines()
timeline.GetClips()
clip.GetName()
clip.GetDuration()
clip.GetMediaProperties()

# Essential for color grading
clip.SetName()
clip.SetColorGradeProperties()
clip.AddFusionComp()

# Essential for rendering
timeline.Render(settings_dict)

# Essential for project management
pm.GetCurrentProject()
project.GetMediaPool()
timeline.GetTrackCount("video")
```

These will be the core functions your MCP tools interact with!
