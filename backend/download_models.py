"""Pre-download every model the pipeline uses, so the first upload is not slow.

Usage: python download_models.py
"""
import numpy as np
from deepface import DeepFace

from config import Config


def main():
    print("--- Drishyamitra: downloading AI models ---")
    dummy = np.zeros((224, 224, 3), dtype=np.uint8)

    print(f"[1/3] Face recognition model ({Config.FACE_MODEL})...")
    DeepFace.build_model(Config.FACE_MODEL)

    print(f"[2/3] Face detector ({Config.FACE_DETECTOR})...")
    DeepFace.represent(dummy, model_name=Config.FACE_MODEL, detector_backend=Config.FACE_DETECTOR, enforce_detection=False)

    print("[3/3] Age / gender / emotion models...")
    DeepFace.analyze(dummy, actions=["age", "gender", "emotion"], detector_backend="skip", enforce_detection=False, silent=True)

    print("All models ready.")


if __name__ == "__main__":
    main()
