"""Naming style formatters for the AI Object Namer addon."""

import re
from typing import Optional


def format_name(name: str, style: str, custom_pattern: Optional[str] = None) -> str:
    """
    Format a name according to the specified style.
    
    Args:
        name: The raw name from AI
        style: Naming style ('descriptive', 'technical', 'blender_prefix', 'custom')
        custom_pattern: Custom pattern for 'custom' style
        
    Returns:
        Formatted name string
    """
    # Clean the name first
    name = clean_name(name)
    
    if style == 'descriptive':
        return format_descriptive(name)
    elif style == 'technical':
        return format_technical(name)
    elif style == 'blender_prefix':
        return format_blender_prefix(name)
    elif style == 'custom' and custom_pattern:
        return format_custom(name, custom_pattern)
    else:
        return name


def clean_name(name: str) -> str:
    """
    Clean a name to be valid for Blender.
    
    Args:
        name: Raw name string
        
    Returns:
        Cleaned name string
    """
    # Remove leading/trailing whitespace
    name = name.strip()
    
    # Remove any quotes
    name = name.strip('"\'')
    
    # Take only the first line
    name = name.split('\n')[0].strip()
    
    # Remove any explanatory text after colon (but preserve prefixes like OBJ_)
    if ':' in name and not name.startswith(('OBJ_', 'MESH_', 'PROP_', 'CURVE_')):
        name = name.split(':')[0].strip()
    
    # Remove common prefixes AI might add
    prefixes_to_remove = [
        "Suggested name: ",
        "Name: ",
        "Object name: ",
        "The object is a ",
        "This is a ",
    ]
    for prefix in prefixes_to_remove:
        if name.lower().startswith(prefix.lower()):
            name = name[len(prefix):]
    
    # Remove characters that Blender doesn't allow in names
    # Blender allows: letters, numbers, underscore, and some special chars
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '', name)
    
    return name.strip()


def format_descriptive(name: str) -> str:
    """
    Format as descriptive name (e.g., 'Wooden Chair', 'Steel Gear').
    
    Args:
        name: Cleaned name string
        
    Returns:
        Descriptive formatted name
    """
    # Capitalize each word
    words = name.replace('_', ' ').replace('-', ' ').split()
    return ' '.join(word.capitalize() for word in words)


def format_technical(name: str) -> str:
    """
    Format as technical name (e.g., 'Chair_01', 'DriveShaft_A').
    
    Args:
        name: Cleaned name string
        
    Returns:
        Technical formatted name
    """
    # Convert to title case and remove spaces
    words = name.replace('_', ' ').replace('-', ' ').split()
    if not words:
        return "Object_01"
    
    # Join with underscores
    base_name = '_'.join(word.capitalize() for word in words)
    
    # Remove any existing suffix
    base_name = re.sub(r'[_\-\d]+$', '', base_name)
    
    return base_name


def format_blender_prefix(name: str, obj_type: str = "OBJ") -> str:
    """
    Format with Blender prefix (e.g., 'OBJ_Chair_001', 'MESH_Gear_Main').
    
    Args:
        name: Cleaned name string
        obj_type: Object type prefix (OBJ, MESH, CURVE, etc.)
        
    Returns:
        Blender prefixed name
    """
    # Convert to title case and remove spaces
    words = name.replace('_', ' ').replace('-', ' ').split()
    if not words:
        return f"{obj_type}_Object_001"
    
    # Join with underscores
    base_name = '_'.join(word.capitalize() for word in words)
    
    # Remove any existing prefix
    for prefix in ['OBJ_', 'MESH_', 'CURVE_', 'PROP_', 'EMPTY_', 'LIGHT_']:
        if base_name.upper().startswith(prefix):
            base_name = base_name[len(prefix):]
            break
    
    return f"{obj_type}_{base_name}"


def format_custom(name: str, pattern: str) -> str:
    """
    Format using custom pattern.
    
    Available placeholders:
        {type} - Object type
        {material} - Material (if detected)
        {shape} - Shape description
        {name} - The AI suggested name
        
    Args:
        name: Cleaned name string
        pattern: Custom pattern string
        
    Returns:
        Custom formatted name
    """
    # For now, just use the name placeholder
    # In a more advanced version, we could parse the name for type/material/shape
    result = pattern.replace('{name}', name)
    result = result.replace('{type}', 'Object')
    result = result.replace('{material}', '')
    result = result.replace('{shape}', '')
    
    # Clean up any double underscores or trailing underscores
    result = re.sub(r'_+', '_', result)
    result = result.strip('_')
    
    return result


def ensure_unique_name(name: str, existing_names: list) -> str:
    """
    Ensure the name is unique by adding a numeric suffix if needed.
    
    Args:
        name: Proposed name
        existing_names: List of existing names to check against
        
    Returns:
        Unique name string
    """
    if name not in existing_names:
        return name
    
    # Find a unique suffix
    counter = 1
    base_name = name
    
    # Check if name already ends with a number
    match = re.search(r'_(\d+)$', name)
    if match:
        base_name = name[:match.start()]
        counter = int(match.group(1)) + 1
    
    while True:
        new_name = f"{base_name}_{counter:03d}"
        if new_name not in existing_names:
            return new_name
        counter += 1
        
        # Safety limit
        if counter > 9999:
            return f"{base_name}_{counter}"
