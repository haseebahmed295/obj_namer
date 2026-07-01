"""AI providers package with factory for creating provider instances."""

if "BaseAIProvider" in locals():
    import importlib
    from . import base_provider
    from . import providers
    importlib.reload(base_provider)
    importlib.reload(providers)

from typing import Dict, Type, List, Optional
from .base_provider import BaseAIProvider, AIResponse, AIBatchResponse
from .providers import (
    OllamaProvider,
    OpenAIProvider,
    AnthropicProvider,
    GeminiProvider,
)
from ..constants import ProviderType
from ..exceptions import AIProviderError


class ProviderFactory:
    """Factory for creating AI provider instances."""
    
    _providers: Dict[str, Type[BaseAIProvider]] = {}
    
    @classmethod
    def register_provider(cls, name: str, provider_class: Type[BaseAIProvider]) -> None:
        """
        Register a new provider class.
        
        Args:
            name: Provider identifier
            provider_class: Provider class to register
        """
        cls._providers[name] = provider_class
    
    @classmethod
    def create_provider(cls, name: str, config: dict) -> BaseAIProvider:
        """
        Create a provider instance by name.
        
        Args:
            name: Provider identifier
            config: Configuration dictionary for the provider
            
        Returns:
            Configured provider instance
            
        Raises:
            ValueError: If provider name is not recognized
        """
        if name not in cls._providers:
            raise ValueError(
                f"Unknown provider: {name}. "
                f"Available providers: {list(cls._providers.keys())}"
            )
        return cls._providers[name](config)
    
    @classmethod
    def get_available_providers(cls) -> List[str]:
        """
        Return list of registered provider names.
        
        Returns:
            List of provider identifier strings
        """
        return list(cls._providers.keys())
    
    @classmethod
    def get_provider_display_name(cls, name: str) -> str:
        """
        Get the display name for a provider.
        
        Args:
            name: Provider identifier
            
        Returns:
            Human-readable provider name
        """
        if name in cls._providers:
            # Create a temporary instance to get the name
            temp_instance = cls._providers[name]({})
            return temp_instance.get_name()
        return name


# Register built-in providers
ProviderFactory.register_provider(ProviderType.OLLAMA.value, OllamaProvider)
ProviderFactory.register_provider(ProviderType.OPENAI.value, OpenAIProvider)
ProviderFactory.register_provider(ProviderType.ANTHROPIC.value, AnthropicProvider)
ProviderFactory.register_provider(ProviderType.GEMINI.value, GeminiProvider)


def create_provider_from_preferences(prefs, scene=None) -> BaseAIProvider:
    """
    Create a provider instance from Blender addon preferences.
    
    Args:
        prefs: Blender addon preferences instance
        scene: Optional scene object for scene-level hint override
        
    Returns:
        Configured provider instance
        
    Raises:
        AIProviderError: If provider cannot be created
    """
    provider_name = prefs.provider
    
    # Determine hint: Scene-level takes priority, fall back to preferences
    use_object_hint = prefs.use_object_hint if hasattr(prefs, 'use_object_hint') else False
    object_hint = prefs.object_hint if hasattr(prefs, 'object_hint') else ''
    
    # Check for scene-level override
    if scene is not None and hasattr(scene, 'obj_namer'):
        scene_props = scene.obj_namer
        if scene_props.use_object_hint:
            use_object_hint = True
            object_hint = scene_props.object_hint
            
    # Determine custom instructions: Scene-level takes priority, fall back to preferences
    use_custom_instructions = prefs.use_custom_instructions if hasattr(prefs, 'use_custom_instructions') else False
    custom_instructions = prefs.custom_instructions if hasattr(prefs, 'custom_instructions') else ''
    
    # Check for scene-level override
    if scene is not None and hasattr(scene, 'obj_namer'):
        scene_props = scene.obj_namer
        if scene_props.use_custom_instructions:
            use_custom_instructions = True
            custom_instructions = scene_props.custom_instructions
    
    all_scene_names = []
    if scene is not None:
        all_scene_names = [o.name for o in scene.objects]
        
    config = {
        'naming_style': prefs.naming_style if hasattr(prefs, 'naming_style') else 'descriptive',
        'timeout': prefs.api_timeout,
        'use_custom_prompt': prefs.use_custom_prompt if hasattr(prefs, 'use_custom_prompt') else False,
        'custom_prompt': prefs.custom_prompt if hasattr(prefs, 'custom_prompt') else '',
        'use_object_hint': use_object_hint,
        'object_hint': object_hint,
        'use_custom_instructions': use_custom_instructions,
        'custom_instructions': custom_instructions,
        'include_current_name': prefs.include_current_name if hasattr(prefs, 'include_current_name') else True,
        'include_all_names': prefs.include_all_names if hasattr(prefs, 'include_all_names') else False,
        'include_dimensions': prefs.include_dimensions if hasattr(prefs, 'include_dimensions') else False,
        'include_collections': prefs.include_collections if hasattr(prefs, 'include_collections') else False,
        'include_materials': prefs.include_materials if hasattr(prefs, 'include_materials') else False,
        'all_scene_names': all_scene_names,
    }
    
    # Add provider-specific configuration
    if provider_name == ProviderType.OLLAMA.value:
        config['base_url'] = prefs.ollama_base_url
        config['model'] = prefs.ollama_model
    elif provider_name == ProviderType.OPENAI.value:
        config['api_key'] = prefs.openai_api_key
        config['model'] = prefs.openai_model
    elif provider_name == ProviderType.ANTHROPIC.value:
        config['api_key'] = prefs.anthropic_api_key
        config['model'] = prefs.anthropic_model
    elif provider_name == ProviderType.GEMINI.value:
        config['api_key'] = prefs.gemini_api_key
        config['model'] = prefs.gemini_model
    
    return ProviderFactory.create_provider(provider_name, config)



__all__ = [
    'BaseAIProvider',
    'AIResponse',
    'AIBatchResponse',
    'ProviderFactory',
    'OllamaProvider',
    'OpenAIProvider',
    'AnthropicProvider',
    'GeminiProvider',
    'create_provider_from_preferences',
]
