"""Constants and enums for the AI Object Namer addon."""

from enum import Enum
from typing import Dict, List, Any


class ProviderType(Enum):
    """Supported AI providers."""
    OLLAMA = "ollama"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"


class NamingStyle(Enum):
    """Naming style options for AI-generated names."""
    DESCRIPTIVE = "descriptive"
    TECHNICAL = "technical"
    BLENDER_PREFIX = "blender_prefix"
    CUSTOM = "custom"


class CaptureAngle(Enum):
    """Predefined capture angles for multi-angle capture."""
    FRONT = "front"
    BACK = "back"
    LEFT = "left"
    RIGHT = "right"
    TOP = "top"
    BOTTOM = "bottom"
    FRONT_LEFT = "front_left"
    FRONT_RIGHT = "front_right"
    BACK_LEFT = "back_left"
    BACK_RIGHT = "back_right"
    ISOMETRIC = "isometric"


# Capture angle configurations (azimuth and elevation in degrees)
# Azimuth: 0 = front, 90 = left, 180 = back, 270 = right
# Elevation: 0 = horizon, 90 = top, -90 = bottom
CAPTURE_ANGLE_CONFIGS: Dict[CaptureAngle, Dict[str, float]] = {
    CaptureAngle.FRONT: {"azimuth": 0, "elevation": 0},
    CaptureAngle.BACK: {"azimuth": 180, "elevation": 0},
    CaptureAngle.LEFT: {"azimuth": 90, "elevation": 0},
    CaptureAngle.RIGHT: {"azimuth": 270, "elevation": 0},
    CaptureAngle.TOP: {"azimuth": 0, "elevation": 90},
    CaptureAngle.BOTTOM: {"azimuth": 0, "elevation": -90},
    CaptureAngle.FRONT_LEFT: {"azimuth": 45, "elevation": 15},
    CaptureAngle.FRONT_RIGHT: {"azimuth": 315, "elevation": 15},
    CaptureAngle.BACK_LEFT: {"azimuth": 135, "elevation": 15},
    CaptureAngle.BACK_RIGHT: {"azimuth": 225, "elevation": 15},
    CaptureAngle.ISOMETRIC: {"azimuth": 45, "elevation": 35.264},  # True isometric
}

# Multi-angle capture presets
# BASIC: 4 cardinal directions (front, back, left, right)
BASIC_ANGLES: List[CaptureAngle] = [
    CaptureAngle.FRONT,
    CaptureAngle.LEFT,
    CaptureAngle.RIGHT,
    CaptureAngle.TOP,
]

# FULL: 8 angles including corners
FULL_ANGLES: List[CaptureAngle] = [
    CaptureAngle.FRONT,
    CaptureAngle.BACK,
    CaptureAngle.LEFT,
    CaptureAngle.RIGHT,
    CaptureAngle.FRONT_LEFT,
    CaptureAngle.FRONT_RIGHT,
    CaptureAngle.BACK_LEFT,
    CaptureAngle.BACK_RIGHT,
]

# COMPLETE: All 11 angles including top/bottom
COMPLETE_ANGLES: List[CaptureAngle] = [
    CaptureAngle.FRONT,
    CaptureAngle.BACK,
    CaptureAngle.LEFT,
    CaptureAngle.RIGHT,
    CaptureAngle.TOP,
    CaptureAngle.BOTTOM,
    CaptureAngle.FRONT_LEFT,
    CaptureAngle.FRONT_RIGHT,
    CaptureAngle.BACK_LEFT,
    CaptureAngle.BACK_RIGHT,
    CaptureAngle.ISOMETRIC,
]

# Preset mapping for preferences
CAPTURE_PRESETS: Dict[str, List[CaptureAngle]] = {
    'single': [CaptureAngle.ISOMETRIC],
    'basic': BASIC_ANGLES,
    'full': FULL_ANGLES,
    'complete': COMPLETE_ANGLES,
}


# Provider display names
PROVIDER_NAMES = {
    ProviderType.OLLAMA: "Ollama (Local)",
    ProviderType.OPENAI: "OpenAI GPT-4o",
    ProviderType.ANTHROPIC: "Anthropic Claude",
    ProviderType.GEMINI: "Google Gemini",
}

# Default models for each provider
DEFAULT_MODELS = {
    ProviderType.OLLAMA: "llava:13b",
    ProviderType.OPENAI: "gpt-4o",
    ProviderType.ANTHROPIC: "claude-3-5-sonnet-latest",
    ProviderType.GEMINI: "gemini-1.5-flash",
}

# Prompts for each naming style
NAMING_STYLE_PROMPTS = {
    NamingStyle.DESCRIPTIVE: (
        "Look at this 3D object and suggest a descriptive English name. "
        "Be specific about material, type, and distinctive features. "
        "Examples: 'Wooden Chair', 'Steel Gear', 'Ceramic Mug'. "
        "Return ONLY the name, nothing else."
    ),
    NamingStyle.TECHNICAL: (
        "Analyze this 3D object and suggest a technical/functional name. "
        "Use underscores and type indicators. "
        "Examples: 'Chair_01', 'DriveShaft_A', 'Container_V2'. "
        "Return ONLY the name, nothing else."
    ),
    NamingStyle.BLENDER_PREFIX: (
        "Identify this 3D object and suggest a Blender-friendly name with prefixes. "
        "Include object type prefix. "
        "Examples: 'OBJ_Chair_001', 'MESH_Gear_Main', 'PROP_Table_Wood'. "
        "Return ONLY the name, nothing else."
    ),
    NamingStyle.CUSTOM: (
        "Suggest a name for this 3D object following the user's custom style. "
        "Return ONLY the name, nothing else."
    ),
}

# Default capture settings
DEFAULT_CAPTURE_RESOLUTION = 512
MIN_CAPTURE_RESOLUTION = 256
MAX_CAPTURE_RESOLUTION = 2048

# Default timeout in seconds
DEFAULT_API_TIMEOUT = 30.0
MIN_API_TIMEOUT = 5.0
MAX_API_TIMEOUT = 120.0

# Ollama default settings
DEFAULT_OLLAMA_URL = "http://localhost:11434"

# Maximum number of objects processed in a single batch naming request
MAX_BATCH_SIZE = 16

# Addon info
ADDON_NAME = "AI Object Namer"
ADDON_VERSION = (1, 0, 0)
ADDON_AUTHOR = "AI Namer Team"
