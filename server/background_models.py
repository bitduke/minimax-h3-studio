"""BiRefNet v2 variants and their independently downloadable checkpoints."""

REPO = "Comfy-Org/BiRefNet-v2"
REVISION = "e24ccf50277839b93bf534a2447f33fc2d141d8e"
FOLDER = "background_removal"
DEFAULT_MODEL = "birefnet-v2-dis5k"
MODELS = {
    DEFAULT_MODEL: {
        "label": "DIS5K",
        "description": "General cutouts with fine details such as hair and wires.",
        "file": "birefnet_v2_dis5k_bf16.safetensors",
        "size": 624812706,
        "sha256": "173c6334faa6e6622a08fbc7ecc69187ccf797323006be9cd51aae31d85a18e1",
    },
    "birefnet-v2-lite": {
        "label": "DIS5K Lite",
        "description": "Faster general cutouts with a smaller checkpoint.",
        "file": "birefnet_v2_lite_dis5k_bf16.safetensors",
        "size": 70840762,
        "sha256": "a48ac78f2032585406560961102e9a217d424c80649ebc737a42d5c09dbc212a",
    },
    "birefnet-v2-cod": {
        "label": "COD",
        "description": "Subjects that blend into their surroundings.",
        "file": "birefnet_v2_cod_bf16.safetensors",
        "size": 624812706,
        "sha256": "ed154cac39f6b67e54da65934902d79d15c414bdd056cb57e03cae8bbc256842",
    },
    "birefnet-v2-hrsod": {
        "label": "HRSOD",
        "description": "The main subject of a high-resolution photo.",
        "file": "birefnet_v2_hrsod_bf16.safetensors",
        "size": 624812706,
        "sha256": "4381665909516655f8c9c12b0182e044f0f24824a6a2ef0ec70ce34c8c6e0ee0",
    },
}
