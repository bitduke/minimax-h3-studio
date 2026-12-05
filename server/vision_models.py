"""Native WeVisOne-VL checkpoints and supported single-image tasks."""

REPO = "Comfy-Org/WeVisOne-VL"
REVISION = "135355350443103e34089dd39264fe0651691929"
FOLDER = "text_encoders"
DEFAULT_MODEL = "wevisone-vl-2b"
MODELS = {
    DEFAULT_MODEL: {
        "label": "2B INT8",
        "file": "wevisone_vl_2b_int8_convrot.safetensors",
        "size": 2890564784,
        "sha256": "88f3b1be21ff0828f20f0a711a14e00c55f401bceafad3c8943b7ce2c577a03e",
    },
    "wevisone-vl-4b": {
        "label": "4B INT8",
        "file": "wevisone_vl_4b_int8_convrot.safetensors",
        "size": 5290417304,
        "sha256": "4acfe262119243f5cf1bf56e8f3035b2acd6857aef7c00053cc8c5146e8721d9",
    },
}
TASKS = {"segmentation": "Cut out", "detection": "Find objects"}
DEFAULT_TASK = "segmentation"
