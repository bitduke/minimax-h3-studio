"""Model choices and shared checkpoints for native ComfyUI image-to-3D jobs."""

PIXAL3D = "pixal3d"
TRELLIS_INT8 = "trellis2-int8"
TRELLIS_BF16 = "trellis2-bf16"
TRELLIS_REPO = "Comfy-Org/TRELLIS.2"
TRELLIS_REVISION = "430a9d09b2416687018c8fe8edced2ad4858a439"
PIXAL_REPO = "Comfy-Org/Pixal3D"

MESH_MODELS = {
    PIXAL3D: {
        "label": "Pixal3D",
        "repo": PIXAL_REPO,
        "file": "pixal3d_int8_convrot.safetensors",
    },
    TRELLIS_INT8: {
        "label": "TRELLIS.2 INT8",
        "repo": TRELLIS_REPO,
        "file": "trellis_2_int8_convrot.safetensors",
        "size": 5253048192,
        "sha256": "d01952ad137213f6a868f86b6b877026276f84af5eec23069217475a0bad3a31",
    },
    TRELLIS_BF16: {
        "label": "TRELLIS.2 BF16",
        "repo": TRELLIS_REPO,
        "file": "trellis_2_bf16.safetensors",
        "size": 10338297616,
        "sha256": "bf8ebe29f2d73722ca8a17b7aa65ef07650eb26d04799ae600482058f96921b5",
    },
}

# Use the same DINOv3 filename as the official combined workflow so existing
# Pixal3D installations can share an encoder as well as the identical VAEs.
MESH_SHARED = {
    "clip": (PIXAL_REPO, "clip_vision", "dino_v3_L_naf_fp32.safetensors"),
    "shape_vae": (PIXAL_REPO, "vae", "trellis_2_shape_vae_bf16.safetensors"),
    "texture_vae": (PIXAL_REPO, "vae", "trellis_2_texture_vae_bf16.safetensors"),
    "background": ("Comfy-Org/BiRefNet", "background_removal", "birefnet.safetensors"),
}
PIXAL_CAMERA = ("Comfy-Org/MoGe", "geometry_estimation", "moge_2_vitl_normal_fp16.safetensors")
MESH_STEPS = (12, 20, 12, 12)


def mesh_model_info(key=PIXAL3D):
    return {
        "unet": MESH_MODELS[key]["file"],
        "sampler": "euler",
        "steps": list(MESH_STEPS),
        "shape_vae": MESH_SHARED["shape_vae"][2],
        "texture_vae": MESH_SHARED["texture_vae"][2],
    }
