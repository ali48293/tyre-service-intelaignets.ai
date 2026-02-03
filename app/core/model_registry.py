from typing import Dict

_model_components: Dict = {}

def set_model_components(components: Dict):
    global _model_components
    _model_components = components

def get_model_components() -> Dict:
    if not _model_components:
        raise RuntimeError("Model components not initialized")
    return _model_components
