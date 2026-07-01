# AI Object Namer - Blender Addon

Automatically name 3D objects in Blender using AI vision analysis.

---

## 1. Features

- **AI-Powered Vision Naming**: The addon automatically renders your object in isolation, sends the image to an AI vision model, and returns a descriptive name based on what it sees.
- **Multiple AI Providers**: Choose the AI backend that fits your workflow. Supports local and private models, as well as state-of-the-art cloud providers.
- **Multi-Angle Capture**: Capture objects from single or multiple angles (up to 11 viewpoints) to improve AI recognition accuracy for complex geometry.
- **Batch Renaming**: Select multiple objects and rename them all at once in a single run. The addon captures and processes each object individually.
- **Customizable Naming Styles**: Format suggested names using predefined styles (descriptive, technical, Blender prefix) or design your own pattern using placeholders.
- **Object Hints & Custom Prompts**: Guide the AI's naming by providing context hints (e.g. *"this is a character"*) or writing fully custom prompt templates.
- **Metadata Context**: Send additional information (such as dimensions, materials, and parent collections) to help the AI make more informed decisions.
- **Clean & Non-Destructive**: Isolates objects temporarily for rendering and seamlessly restores your viewport, collections, and camera states.

---

## 2. Installation

1. **Download the Addon**: Download or clone this repository. Keep the folder name as `obj_namer` (or zip the folder if installing via zip).
2. **Install in Blender**:
   - In Blender, go to `Edit > Preferences > Add-ons` (or `Get Extensions` in Blender 4.2+).
   - Click the arrow menu in the top right and select **Install from Disk...**
   - Navigate to the `obj_namer` folder or zip file and select it.
3. **Enable the Addon**: Check the box next to **AI Object Namer** to enable it.

---

## 3. AI Configuration

Configure your preferred AI provider in the addon preferences (`Edit > Preferences > Add-ons > AI Object Namer`).

### Option A: Ollama (Local, Free & Private)

1. Download and install Ollama from [ollama.com](https://ollama.com).
2. Start the Ollama server in your terminal:
   ```bash
   ollama serve
   ```
3. Open another terminal and pull a vision-capable model (we recommend `llava:13b` or `llava:7b`):
   ```bash
   ollama pull llava:13b
   ```
4. In the Blender addon preferences, set the provider to **Ollama (Local)**.

### Option B: Cloud Providers (API)

1. Get an API key from your chosen provider:
   - **OpenAI GPT-4o**: Obtain a key from [OpenAI API Keys](https://platform.openai.com/api-keys).
   - **Anthropic Claude**: Obtain a key from the [Anthropic Console](https://console.anthropic.com/).
   - **Google Gemini**: Obtain a key from [Google AI Studio](https://aistudio.google.com/app/apikey).
2. In the Blender addon preferences, select your provider and paste your API key.
3. **Install Python Dependencies** (if needed):
   Depending on your Blender version and provider, you may need to install the corresponding Python packages:
   ```bash
   # For OpenAI
   pip install openai
   
   # For Anthropic
   pip install anthropic
   
   # For Google Gemini
   pip install google-generativeai
   
   # For Ollama (usually pre-installed or uses urllib)
   pip install requests
   ```

> [!IMPORTANT]
> **Internet and API Key Requirement**
> If you do not use a local AI provider (like Ollama), you **must** have an active internet connection and a valid API key for your chosen cloud provider (OpenAI, Anthropic, or Google Gemini) to communicate with their servers.

---

## 4. Usage & Features Guide

### Basic Usage

1. **Select Object(s)**: In Object Mode, select one or more objects you want to rename.
2. **Open the Sidebar**: Press `N` in the 3D viewport to open the sidebar, then click on the **AI Namer** tab.
3. **Configure Settings**: Choose your naming style and any additional guidelines.
4. **Rename**:
   - Click **Name Selected Object** to rename the active object.
   - Click **Name All Selected** to batch process all selected objects.

---

### In-Depth Features

#### Naming Styles
Choose from the following conventions to match your project needs:

| Style | Example Output | Description |
|---|---|---|
| **Descriptive** | `Wooden Chair`, `Steel Gear` | Natural and readable naming. |
| **Technical** | `Chair_01`, `DriveShaft_A` | Functional and standard naming. |
| **Blender Prefix** | `OBJ_Chair_001`, `MESH_Gear_Main` | Structured names based on Blender object/mesh types. |
| **Custom** | `{type}_{name}_{material}` | Customize using placeholders (e.g. `{type}`, `{name}`, `{material}`). |

#### Multi-Angle Capture
For complex models, a single perspective might hide defining details. Increase recognition accuracy using one of the capture presets:
- **Single**: Captures a single isometric perspective.
- **Basic (4 angles)**: Captures Front, Left, Right, and Top.
- **Full (8 angles)**: Captures Cardinal and Corner angles.
- **Complete (11 angles)**: Captures all directions, including top and bottom views.

#### Object Hints & Custom Prompts
- **Hints**: Give the AI hints to place the object in context (e.g., *"sci-fi vehicle props"*, *"low-poly assets"*).
- **Custom Instructions**: Control formatting rules, e.g., *"use camelCase"*, *"all lowercase"*, or *"strictly scientific names"*.

#### Metadata Context
You can toggle sending auxiliary information to the AI, including:
- Current object name
- Dimensions (Width × Depth × Height)
- Material names applied to the object
- Active parent collections
- Names of other objects in the scene (for context)

---

### Troubleshooting

- **"Ollama is not running"**: Ensure the Ollama background service is running (`ollama serve`) and that you have pulled the model (`ollama pull llava:13b`).
- **"API key not configured"**: Verify that you selected the correct provider in addon preferences and pasted the API key without trailing spaces.
- **"Request timed out"**: Increase the API Timeout in the capture settings panel or verify your internet connection.
- **"Failed to capture object"**: Ensure you are in Object Mode, the object is visible in the viewport, and it has valid geometry.

---

### Project Structure

```
obj_namer/
├── __init__.py              # Addon entry point and property registration
├── operators.py             # Operators for capturing and renaming
├── panels.py                # 3D Viewport sidebar UI panels
├── preferences.py           # Addon configuration and preferences
├── viewport_capture.py      # Scene isolation, camera setup, and capture logic
├── naming_styles.py         # Formatting and cleaning suggested names
├── constants.py             # Enums, default prompts, and presets
├── exceptions.py            # Custom addon exceptions
└── ai/                      # AI Provider module
    ├── __init__.py          # Provider factory
    ├── base_provider.py     # Base interface for providers
    └── providers/           # Provider-specific implementations
        ├── ollama_provider.py
        ├── openai_provider.py
        ├── anthropic_provider.py
        └── gemini_provider.py
```

### Requirements

- **Blender**: 4.2.0 or later (Tested on 5.0+)
- **Python**: 3.10+ (bundled with Blender)
- **Network**: Internet connection required for cloud providers; local connection only for Ollama.

### License & Contributing

This addon is released under the **GPL-3.0-or-later** license. Contributions, bug reports, and pull requests are welcome!
