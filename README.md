# AI Object Namer - Blender Addon

Automatically name 3D objects in Blender using AI vision analysis.

## Features

- **AI-Powered Naming**: Uses vision AI to analyze your 3D objects and suggest descriptive names
- **Multiple AI Providers**: Support for local (Ollama) and cloud-based AI providers
- **Batch Processing**: Rename multiple objects at once
- **Customizable Naming Styles**: Choose from descriptive, technical, or Blender-prefixed naming conventions
- **Easy to Use**: Simple panel in the 3D viewport sidebar

## Supported AI Providers

| Provider | Type | Requirements |
|----------|------|--------------|
| **Ollama (Local)** | Free, Local | Install Ollama + pull vision model |
| **OpenAI GPT-4o** | Cloud, Paid | OpenAI API key |
| **Anthropic Claude** | Cloud, Paid | Anthropic API key |
| **Google Gemini** | Cloud, Paid | Google AI API key |

## Installation

### 1. Install the Addon

1. Download or clone this repository
2. In Blender, go to `Edit > Preferences > Add-ons`
3. Click `Install...` and select the `obj_namer` folder (or zip it first)
4. Enable the addon by checking the box

### 2. Configure AI Provider

#### Option A: Ollama (Recommended - Free & Local)

1. Install Ollama from [ollama.ai](https://ollama.ai)
2. Open a terminal and run:
   ```bash
   # Start Ollama server
   ollama serve
   
   # In another terminal, pull a vision model
   ollama pull llava:13b
   ```
3. In Blender, go to the addon preferences and select "Ollama (Local)"

#### Option B: Cloud Providers

1. Get an API key from your chosen provider:
   - [OpenAI](https://platform.openai.com/api-keys)
   - [Anthropic](https://console.anthropic.com/)
   - [Google AI Studio](https://aistudio.google.com/app/apikey)

2. In Blender, go to `Edit > Preferences > Add-ons > AI Object Namer`
3. Select your provider and enter the API key

### 3. Install Python Dependencies (if needed)

For cloud providers, you may need to install additional packages:

```bash
# For OpenAI
pip install openai

# For Anthropic
pip install anthropic

# For Google Gemini
pip install google-generativeai

# For Ollama (usually pre-installed)
pip install requests
```

## Usage

1. **Select Object(s)**: In Object Mode, select one or more objects you want to rename

2. **Open AI Namer Panel**: Press `N` in the 3D viewport to open the sidebar, then click the "AI Namer" tab

3. **Choose Naming Style**:
   - **Descriptive**: Natural names like "Wooden Chair", "Steel Gear"
   - **Technical**: Functional names like "Chair_01", "DriveShaft_A"
   - **Blender Prefix**: Prefixed names like "OBJ_Chair_001", "MESH_Gear_Main"
   - **Custom**: Define your own pattern

4. **Click to Rename**:
   - "Name Selected Object" - Rename the active object
   - "Name All Selected (N)" - Batch rename all selected objects

## Settings

### Capture Settings
- **Resolution**: Viewport capture resolution (256-2048 pixels)
- **API Timeout**: Maximum time to wait for AI response

### Naming Styles
- **Descriptive**: Best for creative projects with natural naming
- **Technical**: Best for technical/engineering projects
- **Blender Prefix**: Best for organized Blender projects
- **Custom**: Use placeholders like `{type}`, `{name}`, `{material}`

## Troubleshooting

### "Ollama is not running"
- Make sure Ollama is installed and running: `ollama serve`
- Check that you've pulled a vision model: `ollama pull llava:13b`

### "API key not configured"
- Go to `Edit > Preferences > Add-ons > AI Object Namer`
- Enter your API key for the selected provider

### "Request timed out"
- Increase the API Timeout in settings
- Check your internet connection (for cloud providers)

### "Failed to capture object"
- Make sure you're in Object Mode
- Try increasing the capture resolution
- Check that the object has visible geometry

## Project Structure

```
obj_namer/
├── __init__.py              # Addon entry point
├── operators.py             # Blender operators
├── panels.py                # UI panels
├── preferences.py           # Addon preferences
├── viewport_capture.py      # Object isolation & capture
├── naming_styles.py         # Name formatting
├── constants.py             # Constants and enums
├── exceptions.py            # Custom exceptions
└── ai/                      # AI providers
    ├── __init__.py          # Provider factory
    ├── base_provider.py     # Abstract base class
    └── providers/
        ├── ollama_provider.py
        ├── openai_provider.py
        ├── anthropic_provider.py
        └── gemini_provider.py
```

## Requirements

- **Blender**: Version 5.0 or later
- **Python**: 3.10+ (usually bundled with Blender)
- **For Ollama**: Ollama installed with a vision model
- **For Cloud Providers**: Valid API key and internet connection

## License

This addon is provided as-is for educational and productivity purposes.

## Contributing

Contributions are welcome! Feel free to:
- Report bugs
- Suggest features
- Submit pull requests
- Add support for new AI providers

## Changelog

### v1.0.0
- Initial release
- Support for Ollama, OpenAI, Anthropic, and Gemini
- Single and batch object naming
- Multiple naming styles
- Viewport capture with object isolation
