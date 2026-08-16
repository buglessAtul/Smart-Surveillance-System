import cv2
import numpy as np
from pathlib import Path


class FaceRecognizer:
    def __init__(self, dataset_path="dataset"):

        self.dataset_path = Path(dataset_path)
        self.dataset_path.mkdir(exist_ok=True)

        # Haar Cascade
        cascade_path = (
            cv2.data.haarcascades +
            "haarcascade_frontalface_default.xml"
        )

        self.face_cascade = cv2.CascadeClassifier(
            cascade_path
        )

        # LBPH Recognizer
        self.recognizer = cv2.face.LBPHFaceRecognizer_create(
            radius=1,
            neighbors=8,
            grid_x=8,
            grid_y=8
        )

        self.label_map = {}
        self.name_to_id = {}
        self.is_trained = False

        self.load_and_train()

    # ---------------------------------------------------------
    # LOAD + TRAIN
    # ---------------------------------------------------------
    def load_and_train(self):

        faces = []
        labels = []

        self.label_map = {}
        self.name_to_id = {}

        if not self.dataset_path.exists():
            return

        person_dirs = [
            d for d in self.dataset_path.iterdir()
            if d.is_dir()
        ]

        label_id = 0

        for person_dir in sorted(person_dirs):

            # ORIGINAL NAME
            name = person_dir.name

            self.label_map[label_id] = name
            self.name_to_id[name] = label_id

            for img_path in person_dir.glob("*"):

                img = cv2.imread(
                    str(img_path),
                    cv2.IMREAD_GRAYSCALE
                )

                if img is None:
                    continue

                # resize
                img = cv2.resize(img, (100, 100))

                # histogram equalization
                img = cv2.equalizeHist(img)

                faces.append(img)
                labels.append(label_id)

            label_id += 1

        if len(faces) > 0:

            self.recognizer.train(
                faces,
                np.array(labels)
            )

            self.is_trained = True

            print(
                f"[FaceRecognizer] "
                f"Trained on {len(faces)} images "
                f"for {len(self.label_map)} persons."
            )

        else:

            self.is_trained = False

            print("[FaceRecognizer] No training data found.")

    # ---------------------------------------------------------
    # FACE DETECTION
    # ---------------------------------------------------------
    def detect_faces(self, frame):

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        gray = cv2.equalizeHist(gray)

        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(60, 60)
        )

        return faces.tolist() if len(faces) else []

    # ---------------------------------------------------------
    # FACE RECOGNITION
    # ---------------------------------------------------------
    def recognize_face(self, frame, face_rect):

        if not self.is_trained:
            return "Unknown", 0.0

        try:

            x, y, w, h = face_rect

            gray = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2GRAY
            )

            gray = cv2.equalizeHist(gray)

            face_roi = gray[y:y+h, x:x+w]

            if face_roi.size == 0:
                return "Unknown", 0.0

            face_roi = cv2.resize(
                face_roi,
                (100, 100)
            )

            face_roi = cv2.equalizeHist(face_roi)

            label, confidence = self.recognizer.predict(
                face_roi
            )

            # -------------------------------------------------
            # BALANCED THRESHOLD
            # -------------------------------------------------

            THRESHOLD = 95

            if confidence < THRESHOLD:

                name = self.label_map.get(
                    label,
                    "Unknown"
                )

            else:

                name = "Unknown"

            print(
                f"[RECOGNITION] "
                f"label={label}, "
                f"confidence={confidence:.2f}, "
                f"name={name}"
            )

            # normalize confidence for UI
            normalized_conf = max(
                0.0,
                1.0 - (confidence / THRESHOLD)
            )

            return name, round(normalized_conf, 2)

        except Exception as e:

            print(f"[FaceRecognizer ERROR] {e}")

            return "Unknown", 0.0

    # ---------------------------------------------------------
    # REGISTER PERSON
    # ---------------------------------------------------------
    def register_person(self, name, images):

        name = name.strip()

        person_dir = self.dataset_path / name

        person_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        existing = list(
            person_dir.glob("*.jpg")
        )

        offset = len(existing)

        for i, img in enumerate(images):

            gray = cv2.cvtColor(
                img,
                cv2.COLOR_BGR2GRAY
            )

            gray = cv2.equalizeHist(gray)

            gray = cv2.resize(
                gray,
                (100, 100)
            )

            img_path = (
                person_dir /
                f"img_{offset + i + 1}.jpg"
            )

            cv2.imwrite(
                str(img_path),
                gray
            )

        print(f"[FaceRecognizer] Registered '{name}'")

        self.load_and_train()

        return True

    # ---------------------------------------------------------
    # USERS
    # ---------------------------------------------------------
    def get_registered_users(self):

        if not self.dataset_path.exists():
            return []

        return [
            d.name
            for d in self.dataset_path.iterdir()
            if d.is_dir()
        ]

    # ---------------------------------------------------------
    # IMAGE COUNT
    # ---------------------------------------------------------
    def get_user_image_count(self, name):

        person_dir = self.dataset_path / name

        if not person_dir.exists():
            return 0

        return len(
            list(person_dir.glob("*"))
        )

    # ---------------------------------------------------------
    # SAMPLE IMAGE
    # ---------------------------------------------------------
    def get_user_sample_image_path(self, name):

        person_dir = self.dataset_path / name

        images = list(person_dir.glob("*"))

        if images:
            return str(images[0])

        return None