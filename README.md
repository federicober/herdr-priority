# Agent Priority for Herdr

Sort the built-in Agents sidebar High → Normal → Low. Within each priority, agents needing input come first, followed by recently finished agents, working agents, idle agents, and agents with unknown status. Newer state changes come first within each group; workspace, tab and pane order resolve remaining ties. Requires Herdr 0.9.5+ and Python 3.9+ on macOS or Linux. The plugin has no runtime dependencies outside Python's standard library.

## Install and use

Install from GitHub, then explicitly enable sorting:

```sh
herdr plugin install federicober/herdr-priority
herdr plugin action invoke herdr.priority.apply
```

For a local checkout, use `herdr plugin link /absolute/path/to/herdr-priority` instead of `install`. No build step is needed.

Focus an agent pane and invoke `herdr.priority.high`, `herdr.priority.normal`, `herdr.priority.low`, or `herdr.priority.cycle` through Herdr's action UI or CLI, for example:

```sh
herdr plugin action invoke herdr.priority.high
```

Normal resets the assignment; cycle goes Normal → High → Low → Normal. Inspect failures with `herdr plugin log list --plugin herdr.priority`.

Herdr allows one custom Agents view: **apply replaces the current view**. Another caller can replace it; startup reapplies it if enabled. `herdr.priority.clear` clears only this plugin's view and preserves assignments.

Priorities follow reported conversation IDs across restarts and moves. Without a conversation ID, priority is temporary and resets when a new agent is detected or a server starts; assign it again if a conversation ID appears later. Servers share plugin state, so startup clears temporary assignments across sessions. A new agent may briefly sort last until its lifecycle hook runs.

## Suggested keybindings

Add these optional bindings to Herdr's `config.toml` to set the focused agent's priority or cycle through the options:

```toml
[[keys.command]]
key = "prefix+shift+h"
type = "plugin_action"
command = "herdr.priority.high"

[[keys.command]]
key = "prefix+shift+m"
type = "plugin_action"
command = "herdr.priority.normal"

[[keys.command]]
key = "prefix+shift+l"
type = "plugin_action"
command = "herdr.priority.low"

[[keys.command]]
key = "prefix+shift+c"
type = "plugin_action"
command = "herdr.priority.cycle"
```

Run `herdr server reload-config` after editing the config.

## Show the priority

Optionally add the label to the default expanded sidebar rows in Herdr's `config.toml`:

```toml
[ui.sidebar.agents]
rows = [["state_icon", "machine", "workspace", "tab"], ["agent", "$herdr_priority_label"]]
```

To style the label, replace `"$herdr_priority_label"` in the second row with:

```toml
{ token = "$herdr_priority_label", fg = "#FFFF00", bold = true }
```

This applies the same style to all priority values. Herdr displays metadata tokens only when they are included in the expanded sidebar rows. Merge this into any existing section or custom rows. Agent-specific `rows_by_agent` overrides need the token too. Run `herdr server reload-config` or choose **reload config** in Herdr. The plugin does not change your config.

## Remove

```sh
herdr plugin action invoke herdr.priority.clear
herdr plugin unlink herdr.priority
```

Unlink leaves the checkout and saved assignments in `HERDR_PLUGIN_STATE_DIR/priority.json`.

## Development and validation

Install [uv](https://docs.astral.sh/uv/) and run:

```sh
uv sync
uv run pytest
```

`uv` creates a project virtual environment and installs pytest as a development dependency. Tests use a temporary mock socket, not a running Herdr session.
