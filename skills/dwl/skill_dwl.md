# The Complete dwl Mastery Guide (Architecture, Configuration, Patching & Hacking)

> **Target Project:** [dwl on Codeberg](https://codeberg.org/dwl/dwl) — *"dwm for Wayland"*, a compact, hackable dynamic tiling Wayland compositor built in C on top of [wlroots](https://gitlab.freedesktop.org/wlroots/wlroots).
> **Goal:** Master every layer of `dwl`—from building and configuring `config.h`, to integrating status bars and Wayland utilities, maintaining clean Git patch stacks, and hacking `dwl.c` directly in C.

## Guide Roadmap

| Module | Topic | Core Outcomes |
| :--- | :--- | :--- |
| **0** | Philosophy, Origin & Design Goals | Understand the suckless heritage of `dwl`, its built-in feature set, and its deliberate non-goals. |
| **1** | Releases, Branches & Building from Source | Match `dwl` versions to `wlroots`, install dependencies, and compile with or without XWayland. |
| **2** | Launching `dwl` & Session Integration | Start `dwl` from a TTY or Display Manager, configure Wayland environment variables, and run nested test sessions. |
| **3** | Deep Dive into `config.def.h` & `config.h` | Master colors, tags, client rules, monitor rules, libinput settings, keybindings, and mouse bindings. |
| **4** | Default Keybindings & Tiling Workflow | Navigate tags, master/stack layouts, floating windows, multi-monitor setups, and VT switching effortlessly. |
| **5** | Status Output, Bars & IPC Ecosystem | Pipe `dwl` status data to external bars like `dwlb` or wire up the `dwl-ipc-unstable-v2` patch. |
| **6** | The Minimalist Wayland Ecosystem | Pair `dwl` with lean Wayland tools for terminals, launchers, screenshots, locking, and screen sharing. |
| **7** | Patching `dwl` Like a Pro | Maintain a clean Git branch-per-patch workflow using [dwl-patches](https://codeberg.org/dwl/dwl-patches) and resolve `.rej` conflicts. |
| **8** | Inside `dwl.c` & `wlroots` Internals | Understand `Client`, `Monitor`, `LayerSurface`, the `wl_listener` event loop, and the `wlr_scene` graph. |
| **9** | Hacking `dwl` in C (Custom Layouts & Actions) | Write your own tiling layout function and custom keybinding action, then debug safely in a nested window. |
| **10** | Troubleshooting & Production Checklist | Solve `wlroots` version mismatches, seat permissions, screen sharing, Java windows, and GPU quirks. |

## Module 0: Philosophy, Origin & Design Goals

### 0.1 What Is `dwl`?
[dwl](https://codeberg.org/dwl/dwl) is a compact, dynamic tiling Wayland compositor created by Devin J. Pohly (originally evolved from the CC0 `TinyWL` example provided by the `wlroots` / Sway developers and later migrated from its [archived GitHub repo](https://github.com/djpohly/dwl) to [Codeberg](https://codeberg.org/dwl/dwl)). It fills the same space in the Wayland ecosystem that `dwm` occupies in X11:
- **Small, readable C codebase:** Primarily a single main C file (`dwl.c`) plus `client.h`, `util.c`, `util.h`, and `config.h`.
- **Compile-time configuration:** Rather than parsing a runtime config language (JSON, TOML, or Lua), you edit `config.h` and recompile in seconds.
- **Extensibility via patches:** Optional features live as community-maintained diffs in [dwl-patches](https://codeberg.org/dwl/dwl-patches) rather than bloating the core compositor.
- **Minimal dependencies:** Relies strictly on core Wayland/wlroots libraries without pulling in font-rendering or widget toolkits.

### 0.2 Built-In Features vs. Deliberate Non-Goals

| Category | Built Into Upstream `dwl` | Deliberately Omitted (Use External Tools or Patches) |
| :--- | :--- | :--- |
| **Window Management** | Dynamic tiling (`tile`, `monocle`, floating), 9 tags (bitmask), client rules, window borders, mouse move/resize. | Arbitrary gaps (`vanitygaps` patch), per-tag layouts (`pertag` patch), window swallowing (`swallow` patch). |
| **Display & Rendering** | Multi-monitor layout (position, rotation/transform), HiDPI/multi-DPI scaling, flicker-free `wlr_scene` damage tracking. | Animations, rounded corners, blur, transparency (patches or heavier compositors). |
| **Wayland Protocols** | `xdg-shell`, `wlr-layer-shell` (with popups), `idle-inhibit`, `xdg-activation` (urgency), `ext-session-lock-v1`, output management. | Custom IPC protocol (`dwl-ipc-unstable-v2` patch). |
| **Status Bar** | Writes state updates (tags, title, app_id, layout) to the `stdin` of the `-s` command. | Built-in drawn status bar (omitted to avoid `fcft`/`cairo`/`pango` dependencies; available via `dwlb` or the `bar` patch). |
| **X11 Compatibility** | Optional XWayland support via `wlroots` (toggled in `config.mk`). | Enabled by default (must be uncommented in `config.mk` when needed). |

## Module 1: Releases, Branches & Building from Source

### 1.1 Matching `dwl` Versions to `wlroots`
Because [wlroots](https://gitlab.freedesktop.org/wlroots/wlroots) evolves rapidly and makes breaking API changes between minor releases (`0.17`, `0.18`, `0.19`, etc.), **your `dwl` version must match the installed `wlroots` minor version**:
- **Stable releases / `0.x` branches:** Target released versions of `wlroots` shipped by Linux distributions (for example, `dwl 0.8` targets `wlroots 0.19`, and `dwl 0.9` targets `wlroots 0.20`, as tracked in the [Arch Linux `dwl` package](https://aur.archlinux.org/packages/dwl)).
- **`main` branch:** Tracks upstream development (often targeting `wlroots` git or the newest release; check the upstream `README.md` before building).

### 1.2 Dependencies

#### Core Dependencies (Required)
- `wayland` (`wayland-server`, `wayland-scanner`)
- `wlroots` (compiled with the `libinput` backend)
- `libinput`
- `xkbcommon`
- `wayland-protocols` (compile-time only; from [wayland-protocols](https://gitlab.freedesktop.org/wayland/wayland-protocols))
- `pkg-config` (compile-time only)
- A C compiler (`gcc` or `clang`) and `make`

#### Optional XWayland Dependencies
Required only if you run legacy X11 applications inside `dwl`:
- `libxcb`
- `libxcb-wm` (`xcb-icccm`)
- `wlroots` compiled with X11/XWayland support
- `Xwayland` (runtime only)

### 1.3 Cloning, Configuring `config.mk`, and Building

```bash
# 1. Clone the official Codeberg repository
git clone https://codeberg.org/dwl/dwl.git
cd dwl

# 2. Check out the release tag matching your system's wlroots version (e.g., v0.8 or v0.7)
git tag -l
git checkout v0.9

# 3. Verify pkg-config can locate wlroots
pkg-config --modversion wlroots-0.20 || pkg-config --modversion wlroots-0.19
```

To enable XWayland, open `config.mk` and uncomment the two XWayland lines:

```makefile
# Uncomment to build XWayland support
XWAYLAND = -DXWAYLAND
XLIBS = xcb xcb-icccm
```

Then build and install:

```bash
# First 'make' automatically copies config.def.h -> config.h if config.h does not exist
make

# Installs /usr/local/bin/dwl and man page /usr/local/share/man/man1/dwl.1
sudo make install
```

> **Tip (Arch Linux / Distro Packaging):** As noted on the [ArchWiki `dwl` page](https://wiki.archlinux.org/title/Dwl), you can also build via package managers (e.g., `makepkg` with AUR [`dwl`](https://aur.archlinux.org/packages/dwl) or [`dwl-git`](https://aur.archlinux.org/packages/dwl-git)) so your package manager tracks installed files cleanly.

## Module 2: Launching `dwl` & Session Integration

### 2.1 Command-Line Flags

| Flag | Purpose | Example |
| :--- | :--- | :--- |
| `-s <cmd>` | Runs `<cmd>` via `/bin/sh -c` after startup and pipes `dwl` status output to its `stdin`. | `dwl -s 'dwlb'` or `dwl -s ~/.config/dwl/autostart.sh` |
| `-d` | Enables verbose `wlroots` debug logging (`WLR_DEBUG`) to `stderr`. | `dwl -d 2> /tmp/dwl.log` |
| `-v` | Prints the `dwl` version and exits. | `dwl -v` |

### 2.2 Starting from a TTY
Log in on a Linux virtual console (e.g., `tty1`) and launch `dwl` inside a D-Bus session so portals, notifications, and audio work properly:

```bash
# ~/.local/bin/start-dwl.sh
#!/bin/sh
export XDG_CURRENT_DESKTOP=wlroots
export XDG_SESSION_TYPE=wayland
export MOZ_ENABLE_WAYLAND=1
export QT_QPA_PLATFORM=wayland
export SDL_VIDEODRIVER=wayland
export _JAVA_AWT_WM_NONREPARENTING=1

exec dbus-run-session -- dwl -s "$HOME/.config/dwl/startup.sh"
```

### 2.3 Starting from a Display Manager
If you use a display manager (`greetd`, `ly`, `sddm`, `gdm`), install or customize `/usr/share/wayland-sessions/dwl.desktop`:

```ini
[Desktop Entry]
Name=dwl
Comment=dwm for Wayland
Exec=dwl -s /usr/local/bin/dwl-startup
Type=Application
```

### 2.4 Nested Testing (Essential for Safe Hacking)
You never need to log out to test a `config.h` change or a `dwl.c` patch. When you run `./dwl` from inside an existing Wayland or X11 session, `wlroots` automatically detects the parent display and opens `dwl` inside a normal floating window:

```bash
# Test your freshly compiled binary safely inside your current session
./dwl -d -s 'foot' 2> /tmp/dwl-nested.log
```

## Module 3: Deep Dive into `config.def.h` & `config.h`

Never edit `config.def.h` for personal preferences alone if you plan to pull upstream updates or apply patches—keep `config.def.h` clean (or patch-tracked) and mirror changes into `config.h`.

### 3.1 Appearance & Focus Behavior

```c
/* Helper macro converting 0xRRGGBBAA hex to float[4] */
#define COLOR(hex)    { ((hex >> 24) & 0xFF) / 255.0f, \
                        ((hex >> 16) & 0xFF) / 255.0f, \
                        ((hex >> 8)  & 0xFF) / 255.0f, \
                        (hex & 0xFF) / 255.0f }

static const int sloppyfocus               = 1; /* 1: focus follows mouse */
static const int bypass_surface_visibility = 0; /* 1: idle-inhibit works even if window is hidden */
static const unsigned int borderpx         = 2; /* Window border width in pixels */

static const float rootcolor[]             = COLOR(0x222222ff);
static const float bordercolor[]           = COLOR(0x444444ff);
static const float focuscolor[]            = COLOR(0x005577ff);
static const float urgentcolor[]           = COLOR(0xff0000ff);
static const float fullscreen_bg[]         = {0.0f, 0.0f, 0.0f, 1.0f};
```

### 3.2 Tagging System (Bitmasks)
Like `dwm`, `dwl` uses **tags** rather than rigid workspaces. Every client and every monitor has a bitmask of tags (`uint32_t`). A window is visible on a monitor whenever `(client->tags & monitor->tagset[monitor->seltags]) != 0`.
- `TAGCOUNT` (default `9`) defines the number of tags (up to 31).
- Tag `1` is bit `0` (`1 << 0 = 0x001`), Tag `2` is bit `1` (`1 << 1 = 0x002`), ..., Tag `9` is bit `8` (`1 << 8 = 0x100`).
- A single window can belong to **multiple tags simultaneously** (e.g., `(1 << 0) | (1 << 2)`), and you can view **multiple tags at once** (`Mod+Ctrl+<N>`).

### 3.3 Client Rules (`rules[]`)
Client rules match newly mapped windows by Wayland `app_id` (or XWayland `WM_CLASS`) and `title` (substring match; `NULL` matches anything):

```c
static const Rule rules[] = {
    /* app_id         title       tags mask   isfloating   monitor (-1 = active) */
    { "Gimp",         NULL,       0,          1,           -1 },
    { "firefox",      NULL,       1 << 8,     0,           -1 }, /* Opens on tag 9 */
    { "pavucontrol",  NULL,       0,          1,           -1 }, /* Always floating */
};
```

> **Tip:** To inspect a running Wayland client's exact `app_id` and `title`, run `dwl -d` or use `lswt` / `dwl`'s status output.

### 3.4 Layouts (`layouts[]`) & Monitor Rules (`monrules[]`)

```c
static const Layout layouts[] = {
    /* symbol     arrange function */
    { "[]=",      tile },
    { "><>",      NULL },    /* NULL arrange function means floating behavior */
    { "[M]",      monocle },
};

static const MonitorRule monrules[] = {
    /* name      mfact  nmaster  scale  layout       rotate/reflect              x     y */
    { "eDP-1",   0.55f, 1,       1.5f,  &layouts[0], WL_OUTPUT_TRANSFORM_NORMAL, 0,    0 },
    { "DP-1",    0.55f, 1,       1.0f,  &layouts[0], WL_OUTPUT_TRANSFORM_NORMAL, 1920, 0 },
    /* Fallback rule (NULL name matches any unspecified monitor; keep last) */
    { NULL,      0.55f, 1,       1.0f,  &layouts[0], WL_OUTPUT_TRANSFORM_NORMAL, -1,   -1 },
};
```

### 3.5 Keyboard (`xkb_rules`) & Trackpad (`libinput`)
`dwl` configures keyboard layouts via `xkbcommon` and pointer/trackpad hardware directly via `libinput`:

```c
static const struct xkb_rule_names xkb_rules = {
    .layout  = "us",
    .options = "ctrl:nocaps", /* Remap Caps Lock to Control */
};

static const int repeat_rate  = 35;  /* Characters per second */
static const int repeat_delay = 250; /* Milliseconds before repeat starts */

static const int tap_to_click            = 1;
static const int natural_scrolling       = 1;
static const int disable_while_typing    = 1;
static const enum libinput_config_accel_profile accel_profile = LIBINPUT_CONFIG_ACCEL_PROFILE_ADAPTIVE;
```

### 3.6 Keybindings (`keys[]`) & Mouse (`buttons[]`)
Use `WLR_MODIFIER_LOGO` (Super/Windows key) or `WLR_MODIFIER_ALT` as `MODKEY`:

```c
#define MODKEY WLR_MODIFIER_LOGO

#define SHCMD(cmd) { .v = (const char*[]){ "/bin/sh", "-c", cmd, NULL } }

static const char *termcmd[] = { "foot", NULL };
static const char *menucmd[] = { "wmenu-run", NULL };

static const Key keys[] = {
    /* modifier                  key                 function        argument */
    { MODKEY,                    XKB_KEY_p,          spawn,          {.v = menucmd} },
    { MODKEY|WLR_MODIFIER_SHIFT, XKB_KEY_Return,     spawn,          {.v = termcmd} },
    { MODKEY,                    XKB_KEY_j,          focusstack,     {.i = +1} },
    { MODKEY,                    XKB_KEY_k,          focusstack,     {.i = -1} },
    { MODKEY,                    XKB_KEY_h,          setmfact,       {.f = -0.05f} },
    { MODKEY,                    XKB_KEY_l,          setmfact,       {.f = +0.05f} },
    { MODKEY,                    XKB_KEY_Return,     zoom,           {0} },
    { MODKEY|WLR_MODIFIER_SHIFT, XKB_KEY_C,          killclient,     {0} },
    { MODKEY,                    XKB_KEY_e,          togglefullscreen,{0} },
    { MODKEY|WLR_MODIFIER_SHIFT, XKB_KEY_Q,          quit,           {0} },
};
```

> **Important `xkbcommon` Detail:** When `WLR_MODIFIER_SHIFT` is held, `dwl` matches the **shifted keysym** (e.g., `XKB_KEY_C` uppercase, `XKB_KEY_Q` uppercase, `XKB_KEY_exclam` for `Shift+1` on US layouts—which is why the `TAGKEYS(KEY, SKEY, TAG)` macro takes both `KEY` and `SKEY`).

## Module 4: Default Keybindings & Tiling Workflow

| Shortcut (Default `MODKEY` = `Alt`) | Action | Function in `dwl.c` |
| :--- | :--- | :--- |
| `Mod + p` | Launch application menu (`wmenu-run`) | `spawn` |
| `Mod + Shift + Return` | Launch terminal (`foot`) | `spawn` |
| `Mod + j` / `Mod + k` | Focus next / previous window in stack | `focusstack` |
| `Mod + i` / `Mod + d` | Increase / decrease number of master windows | `incnmaster` |
| `Mod + h` / `Mod + l` | Shrink / grow master area width (`mfact`) | `setmfact` |
| `Mod + Return` | Promote focused window to master (or swap) | `zoom` |
| `Mod + Tab` | Toggle between current and previous tagset | `view` |
| `Mod + Shift + c` | Close focused client | `killclient` |
| `Mod + t` / `Mod + f` / `Mod + m` | Switch layout: Tiled `[]=` / Floating `><>` / Monocle `[M]` | `setlayout` |
| `Mod + Space` | Toggle between current and previous layout | `setlayout` |
| `Mod + Shift + Space` | Toggle floating state on focused window | `togglefloating` |
| `Mod + e` | Toggle fullscreen on focused window | `togglefullscreen` |
| `Mod + 1..9` | View tag `1..9` | `view` |
| `Mod + Ctrl + 1..9` | Toggle tag `1..9` into current view (multi-tag) | `toggleview` |
| `Mod + Shift + 1..9` | Move focused window to tag `1..9` | `tag` |
| `Mod + Ctrl + Shift + 1..9` | Toggle tag `1..9` on focused window | `toggletag` |
| `Mod + 0` / `Mod + Shift + 0` | View all tags / Pin focused window to all tags | `view` / `tag` |
| `Mod + ,` / `Mod + .` | Focus previous / next monitor | `focusmon` |
| `Mod + Shift + ,` / `Mod + Shift + .` | Move focused window to previous / next monitor | `tagmon` |
| `Mod + Left Drag` / `Mod + Right Drag` | Move / resize floating window with mouse | `moveresize` |
| `Ctrl + Alt + F1..F12` | Switch Linux virtual terminal (VT) | `chvt` |
| `Mod + Shift + q` | Quit `dwl` | `quit` |

## Module 5: Status Output, Bars & IPC Ecosystem

### 5.1 Native Status Output (`-s` stdin Protocol)
Whenever window focus, title, layout, or tag state changes, `dwl` writes newline-delimited status lines to the `stdin` of the command passed to `-s`. Each line begins with the monitor output name (e.g., `eDP-1`) followed by the property and value:
- `<output> title <window title>`
- `<output> appid <window app_id>`
- `<output> layout <layout symbol>`
- `<output> selmon <0|1>`
- `<output> tags <occupied_mask> <selected_mask> <client_tags_mask> <urgent_mask>`

### 5.2 Choosing a Status Bar

| Bar | Mechanism | Dependencies | Best For |
| :--- | :--- | :--- | :--- |
| [dwlb](https://github.com/kolunmi/dwlb) | Native `stdin` OR `dwl-ipc-unstable-v2` (`-ipc`) | `libwayland-client`, `libwayland-cursor`, `pixman`, `fcft` | Fastest, lightest `dwm`-style bar with clickable tags and inline `^fg()`/`^bg()`/`^lm()` status commands. |
| **Built-in `bar` patch** | Compiled directly into `dwl` | `fcft`, `pixman` | Users who want a zero-IPC, single-binary `dwm` experience. |
| **somebar** | Native `stdin` | `wayland`, `cairo`, `pango` | Minimal C++ bar mirroring `dwm`'s bar look. |
| **Waybar** | `dwl-ipc-unstable-v2` patch (`dwl/tags`, `dwl/window`) | GTK3 / wlroots layer-shell | Rich CSS-styled panels, system tray, and widgets. |

### 5.3 Example: Running `dwl` with `dwlb` and a Live Status Script

```sh
#!/bin/sh
# ~/.config/dwl/startup.sh — invoked via: dwl -s "$HOME/.config/dwl/startup.sh"

# Start wallpaper and notification daemon in the background
wbg "$HOME/Pictures/wallpaper.png" &
mako &

# Feed custom right-side status text into dwlb every 2 seconds
(
    while true; do
        BAT=$(cat /sys/class/power_supply/BAT0/capacity 2>/dev/null || echo "AC")
        CLK=$(date "+%Y-%m-%d %H:%M")
        dwlb -status all "BAT: ${BAT}% | ${CLK}"
        sleep 2
    done
) &

# Keep dwlb in the foreground so it receives dwl's status lines on stdin
exec dwlb -font "monospace:size=10"
```

## Module 6: The Minimalist Wayland Ecosystem for `dwl`

Because `dwl` focuses strictly on compositing and window management, pair it with lean, Wayland-native utilities that speak standard `wlroots` / Wayland protocols:

| Role | X11 / `dwm` Equivalent | Recommended Wayland Tool(s) | Notes |
| :--- | :--- | :--- | :--- |
| **Terminal** | `st`, `xterm` | `foot` (default in `dwl`), `alacritty`, `ghostty` | `foot --server` + `footclient` launches near-instantly with minimal RAM. |
| **App Launcher** | `dmenu` | `wmenu` (`wmenu-run`), `fuzzel`, `bemenu`, `tofi` | `wmenu` is the direct suckless-style Wayland replacement for `dmenu`. |
| **Wallpaper** | `feh`, `xwallpaper` | `wbg`, `swaybg` | Uses `wlr-layer-shell` background layer (`LyrBg`). |
| **Screen Locker** | `slock` | `waylock`, `swaylock` | Uses `ext-session-lock-v1` (natively supported by `dwl`). |
| **Screenshots** | `scrot`, `maim` | `grim` + `slurp` + `wl-clipboard` | Region copy: `grim -g "$(slurp)" - \| wl-copy` (see [ArchWiki `dwl`](https://wiki.archlinux.org/title/Dwl)). |
| **Display Config** | `xrandr`, `arandr` | `wlr-randr`, `kanshi`, `wdisplays` | `kanshi` auto-applies multi-monitor profiles on hotplug. |
| **Notifications** | `dunst` | `mako`, `fnott` | Lightweight layer-shell notification daemons. |
| **Screen Sharing** | X11 capture | `xdg-desktop-portal-wlr` + `pipewire` | Required for OBS Studio, Zoom, and browser screen sharing. |
| **Audio / Brightness** | `amixer`, `xbacklight` | `wpctl` (WirePlumber), `brightnessctl` | Bind directly to `XF86Audio*` / `XF86MonBrightness*` keys in `config.h`. |

## Module 7: Patching `dwl` Like a Pro (Git Workflow)

### 7.1 Popular Community Patches ([dwl-patches](https://codeberg.org/dwl/dwl-patches))

| Patch | What It Adds |
| :--- | :--- |
| `ipc` | Implements `dwl-ipc-unstable-v2` so bars (`dwlb -ipc`, Waybar) can both read state and send tag/layout click commands. |
| `bar` | Adds a native `dwm`-style drawn status bar inside `dwl` using `fcft` and `pixman`. |
| `vanitygaps` | Configurable inner and outer window gaps (horizontal/vertical) with runtime keybindings. |
| `pertag` | Remembers separate `mfact`, `nmaster`, and layout per tag instead of globally per monitor. |
| `swallow` | Terminal windows automatically hide ("swallow") while a child GUI app (`mpv`, `zathura`) they spawned is open. |
| `autostart` | Runs commands defined in a `const char *autostart[]` array in `config.h` and cleans them up on exit. |
| `scratchpads` | Toggleable floating scratchpad windows bound to dedicated keys. |
| `movestack` | Moves the focused window up/down within the tiling stack (`Mod+Shift+j` / `Mod+Shift+k`). |
| `warpcursor` | Warps the mouse cursor to the center of the newly focused window or monitor. |
| `centeredmaster` / `bottomstack` | Additional tiling layouts beyond `tile` and `monocle`. |
| `better-resize` | Flexible mouse resizing modes (nearest corner, lock cursor, or disable warping) instead of always warping to bottom-right. |

### 7.2 Clean Branch-per-Patch Git Workflow
Never apply patches directly onto `main`—you will lose track of which lines belong to which patch when upgrading to a new `dwl` / `wlroots` release. Use isolated Git branches:

```bash
# 1. Start from the target release tag
git checkout -b my-dwl v0.8

# 2. Apply a patch cleanly and inspect any conflicts
git apply --check ../patches/vanitygaps.patch
git apply ../patches/vanitygaps.patch

# 3. If git apply fails, use 3-way merge or patch(1) and resolve .rej files manually
patch -p1 < ../patches/vanitygaps.patch
# Inspect any *.rej files, apply the hunks by hand, then delete *.rej and *.orig

# 4. Commit each patch separately for clean history and easy bisecting
git add -A
git commit -m "patch: add vanitygaps"

# 5. Keep personal config.h changes in their own final commit
git add config.h config.mk
git commit -m "config: personal keybindings and XWayland"
```

When a new `dwl` release arrives (e.g., `v0.9`), create a fresh branch from the new tag and `git cherry-pick` or re-apply your small patch commits one by one.

## Module 8: Inside `dwl.c` — Source Code Architecture & `wlroots` Internals

Reading `dwl.c` is one of the best ways to learn real-world C systems programming and Wayland compositing.

### 8.1 Repository File Map

| File | Responsibility |
| :--- | :--- |
| `dwl.c` | Entire compositor core: Wayland server setup, event listeners, input handling, layouts, scenegraph management, and IPC/status output. |
| `config.def.h` | Default compile-time configuration template (copied to `config.h` on first build). |
| `client.h` | Inline abstraction helpers unifying `wlr_xdg_surface` (native Wayland) and `wlr_xwayland_surface` (X11) behind a single `Client *` API (`client_get_appid`, `client_set_size`, `client_send_close`, etc.). |
| `util.c` / `util.h` | Small utility helpers (`die()` for fatal error exit, `ecalloc()` for checked zeroed allocation, `fd_set_nonblock()`). |
| `Makefile` & `config.mk` | Generates Wayland protocol headers/C files via `wayland-scanner` and compiles/links `dwl`. |

### 8.2 Core Data Structures
1. **`Client`:** Represents a managed window (either `XDGShell` or `X11`). Holds:
   - `struct wl_list link` (insertion/tiling order) and `struct wl_list flink` (focus history order — MRU stack).
   - `struct wlr_scene_tree *scene` and `struct wlr_scene_rect *border[4]` (top/bottom/left/right border rectangles).
   - `struct wlr_box geom` (current `x, y, width, height`), `prev` (saved geometry before fullscreen/floating).
   - `uint32_t tags`, `Monitor *mon`, `unsigned int bw`, `int isfloating, isurgent, isfullscreen`.
2. **`Monitor`:** Represents a physical or nested output (`struct wlr_output *wlr_output`). Holds:
   - `struct wlr_box m` (full monitor area) and `struct wlr_box w` (usable window area after subtracting `wlr-layer-shell` exclusive zones like status bars).
   - `unsigned int tagset[2]` and `unsigned int seltags` (0 or 1, enabling `Mod+Tab` toggle).
   - `const Layout *lt[2]` and `unsigned int sellt` (enabling `Mod+Space` layout toggle).
   - `float mfact` (master area ratio, e.g., `0.55f`) and `int nmaster`.
3. **`LayerSurface`:** Represents panels, bars, wallpapers, and launchers created via `wlr-layer-shell-v1`. Participates in `arrangelayers()` to reserve exclusive screen edges so tiled windows never overlap your status bar.

### 8.3 The `wl_listener` / `wl_container_of` Event Pattern
Wayland and `wlroots` use an intrusive doubly-linked list event system in pure C. Every event handler follows this exact pattern:

```c
/* 1. Embed a wl_listener inside your struct (e.g., Client) */
struct wl_listener map;

/* 2. Register the callback and attach it to a wl_signal */
c->map.notify = mapnotify;
wl_signal_add(&xdg_surface->surface->events.map, &c->map);

/* 3. Inside the callback, recover the enclosing Client* using wl_container_of */
void mapnotify(struct wl_listener *listener, void *data) {
    Client *c = wl_container_of(listener, c, map);
    /* 'c' is now a valid pointer to the Client that emitted 'map' */
}
```

### 8.4 The `wlr_scene` Scenegraph Layer Stack
Instead of manually issuing OpenGL/Vulkan draw calls, `dwl` delegates rendering and damage tracking to `wlroots`'s scenegraph (`wlr_scene`). Every visible node lives in one of 8 ordered layer trees (bottom to top):

| Layer Index | Name | Contents |
| :--- | :--- | :--- |
| 0 | `LyrBg` | Layer-shell background surfaces (wallpapers like `wbg`/`swaybg`). |
| 1 | `LyrBottom` | Layer-shell bottom surfaces. |
| 2 | `LyrTile` | Tiled normal windows. |
| 3 | `LyrFloat` | Floating windows and dialogs. |
| 4 | `LyrTop` | Layer-shell top surfaces (status bars like `dwlb`, Waybar). |
| 5 | `LyrFS` | Fullscreen windows (cover status bars). |
| 6 | `LyrOverlay` | Layer-shell overlay surfaces (notifications, launchers like `wmenu`). |
| 7 | `LyrBlock` | Session lock surfaces (`ext-session-lock-v1`, e.g., `waylock`), covering everything. |

### 8.5 Window Lifecycle in `dwl.c`
1. **`setup()`** initializes `wl_display`, `wlr_backend`, `wlr_renderer`, `wlr_allocator`, `wlr_scene`, `wlr_output_layout`, `wlr_xdg_shell`, `wlr_layer_shell_v1`, `wlr_seat`, and `wlr_cursor`.
2. **`run(startup_cmd)`** creates the Wayland socket (`WAYLAND_DISPLAY`), spawns the `-s` command, and blocks inside `wl_display_run(dpy)`.
3. **`createnotify()`** allocates a `Client` when an app creates an `xdg_toplevel`.
4. **`mapnotify()`** attaches the client to the scenegraph, applies matching `rules[]`, assigns it to a `Monitor`, calls `arrange(m)`, and focuses it via `focusclient()`.
5. **`arrange(m)`** hides invisible clients (`wlr_scene_node_set_enabled`), then invokes the active layout function (`m->lt[m->sellt]->arrange(m)`, such as `tile(m)`).
6. **`unmapnotify()` / `destroynotify()`** removes the client from `clients` and `fstack`, removes listeners, frees `Client`, and re-runs `arrange()` + `focusclient(focustop(selmon))`.

## Module 9: Hacking `dwl` in C (Custom Layouts & Actions)

### 9.1 Writing a Custom Tiling Layout (`bstack` — Bottom Stack)
A layout function in `dwl.c` has the signature `void layout_fn(Monitor *m)`. It iterates over all visible, non-floating, non-fullscreen clients on `m` using `wl_list_for_each(c, &clients, link)` and positions each one with `resize(c, box, 0)`.

Here is a complete, production-ready **Bottom Stack (`TTT`)** layout (master windows on top, stack windows arranged horizontally along the bottom):

```c
/* 1. Add prototype near the top of dwl.c */
static void bstack(Monitor *m);

/* 2. Implement bstack() in dwl.c */
void
bstack(Monitor *m)
{
    unsigned int i, n = 0;
    int mh, mx, my, sx, sy, sw, sh;
    Client *c;

    wl_list_for_each(c, &clients, link) {
        if (VISIBLEON(c, m) && !c->isfloating && !c->isfullscreen)
            n++;
    }
    if (n == 0)
        return;

    if (n > m->nmaster) {
        mh = m->nmaster ? (int)(m->w.height * m->mfact) : 0;
    } else {
        mh = m->w.height;
    }

    i = 0;
    mx = m->w.x;
    my = m->w.y;
    sx = m->w.x;
    sy = m->w.y + mh;
    sh = m->w.height - mh;

    wl_list_for_each(c, &clients, link) {
        if (!VISIBLEON(c, m) || c->isfloating || c->isfullscreen)
            continue;
        if (i < m->nmaster) {
            unsigned int mcount = MIN(n, m->nmaster) - i;
            int mw = (m->w.x + m->w.width - mx) / (int)mcount;
            resize(c, (struct wlr_box){
                .x = mx, .y = my, .width = mw, .height = mh
            }, 0);
            mx += c->geom.width;
        } else {
            unsigned int scount = n - i;
            sw = (m->w.x + m->w.width - sx) / (int)scount;
            resize(c, (struct wlr_box){
                .x = sx, .y = sy, .width = sw, .height = sh
            }, 0);
            sx += c->geom.width;
        }
        i++;
    }
}
```

Then register it in `config.h`:

```c
static const Layout layouts[] = {
    /* symbol     arrange function */
    { "[]=",      tile },
    { "><>",      NULL },
    { "[M]",      monocle },
    { "TTT",      bstack },
};

/* Inside keys[]: */
{ MODKEY, XKB_KEY_u, setlayout, {.v = &layouts[3]} },
```

### 9.2 Debugging Your `dwl` Changes Safely
1. **Compile with debug symbols and ASan** (temporarily in `config.mk`):
   ```makefile
   CFLAGS = -g -O1 -fsanitize=address,undefined
   ```
2. **Run nested with `-d`:**
   ```bash
   ./dwl -d -s 'foot' 2> /tmp/dwl-debug.log
   ```
3. **Inspect crashes with `gdb`:**
   ```bash
   gdb -ex run --args ./dwl -d
   # After a crash, run: bt full
   ```

## Module 10: Troubleshooting & Production Checklist

| Symptom | Root Cause | Fix |
| :--- | :--- | :--- |
| **Compile error: `wlroots` header / function mismatch** | Installed `wlroots` version does not match your `dwl` branch/tag. | Check `pkg-config --modversion wlroots-*` and check out the matching `dwl` release tag (`v0.7` for `wlroots 0.18`, `v0.8` for `wlroots 0.19`). |
| **Black screen or `Unable to create backend` on TTY** | Missing seat daemon or user permissions. | Ensure `systemd-logind`, `elogind`, or `seatd` is running, and your user is in the `seat` / `video` / `input` groups as required by your distro. |
| **Java GUI apps (IntelliJ, Ghidra) render blank** | AWT assumes a reparenting X11 WM. | Export `_JAVA_AWT_WM_NONREPARENTING=1` before starting `dwl` (per [ArchWiki `dwl`](https://wiki.archlinux.org/title/Dwl)). |
| **Small gaps around terminal windows** | Terminals snap to character-cell increments. | Configure terminal padding or adjust `resizehints` behavior (via patch or terminal config). |
| **Screen sharing fails in browsers / OBS** | Portal lacks `WAYLAND_DISPLAY` and `XDG_CURRENT_DESKTOP` in D-Bus environment. | Run `dbus-update-activation-environment --systemd WAYLAND_DISPLAY XDG_CURRENT_DESKTOP=wlroots` (or equivalent) in your `-s` startup script with `xdg-desktop-portal-wlr` installed. |
| **Missing cursor or tearing on NVIDIA** | Legacy NVIDIA KMS / hardware cursor quirks. | Enable kernel parameter `nvidia_drm.modeset=1`; on older `wlroots` builds, set `WLR_NO_HARDWARE_CURSORS=1`. |
| **No sound / notifications / keyring** | `dwl` launched without a D-Bus session. | Start `dwl` via `dbus-run-session -- dwl ...` when launching from a raw TTY. |
