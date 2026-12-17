'''Utility module for label mappings used across backend.

Provides original class index to label mapping and display label mapping.
The second-stage model outputs original class indices (0: Normal, 1: Violence, 2: Weaponized).
We want to present class "Weaponized" as "Aggression" in UI and API responses.
''' 

# Original model class index to label
LABEL_MAP = {
    0: "Normal",
    1: "Violence",
    2: "Weaponized",
}

# Display label mapping (used for API/UI)
DISPLAY_LABELS = {
    0: "Normal",
    1: "Violence",
    2: "Aggression",
}

def get_original_label(idx: int) -> str:
    """Return the original model label for a given class index."""
    return LABEL_MAP.get(idx, "Unknown")

def get_display_label(idx: int) -> str:
    """Return the user‑facing display label for a given class index."""
    return DISPLAY_LABELS.get(idx, "Unknown")

def map_original_to_display(label: str) -> str:
    """Map an original label string to its display counterpart.

    Useful when we have a label like "Weaponized" and need to show "Aggression".
    """
    reverse_map = {v: k for k, v in LABEL_MAP.items()}
    idx = reverse_map.get(label)
    if idx is None:
        return label
    return DISPLAY_LABELS.get(idx, label)
