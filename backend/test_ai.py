"""Manual smoke test for the DeepFace pipeline.

Usage:  python test_ai.py path/to/photo.jpg
The first run downloads model weights (~600MB) into ~/.deepface.
"""
import os
import sys

from services.ai_service import process_image_pipeline

DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "samples", "test.png")


def main():
    image = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    if not os.path.exists(image):
        print(f"Image not found: {image}\nUsage: python test_ai.py path/to/photo.jpg")
        sys.exit(1)
    print("Running DeepFace (RetinaFace + Facenet512). First run downloads model weights, please wait...")
    faces = process_image_pipeline(image)
    print(f"Detected {len(faces)} face(s)")
    for i, face in enumerate(faces, 1):
        print(
            f"  #{i}: box={face['facial_area']} confidence={face['confidence']:.3f} "
            f"age={face['age']} gender={face['gender']} emotion={face['emotion']} "
            f"embedding_dims={len(face['embedding'])}"
        )
    print("AI setup successful!" if faces else "Pipeline ran, but no face was found in this image.")


if __name__ == "__main__":
    main()
