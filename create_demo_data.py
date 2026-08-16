"""
Demo script - creates sample data to test the dashboard without real cameras.
Run this BEFORE app.py if you want pre-populated data.
"""

import csv
import os
import cv2
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
import random


def create_demo_data():
    print("Creating demo data...")

    # Create dataset dir
    Path("dataset").mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)

    # Create some synthetic face-like images for 3 demo users
    demo_users = ["Alice_Johnson", "Bob_Smith", "Charlie_Brown"]

    for i, name in enumerate(demo_users):
        person_dir = Path("dataset") / name
        person_dir.mkdir(exist_ok=True)

        for j in range(6):
            # Create a synthetic face image (oval + features)
            img = np.zeros((100, 100), dtype=np.uint8)
            # Add noise for variation
            noise = np.random.randint(0, 50, (100, 100), dtype=np.uint8)
            img = cv2.add(img, noise)
            
            # Skin-like oval
            cv2.ellipse(img, (50, 55), (32, 40), 0, 0, 360, 180, -1)
            # Eyes
            eye_offset = j % 3 - 1  # slight variation
            cv2.circle(img, (35 + eye_offset, 45), 6, 50, -1)
            cv2.circle(img, (65 + eye_offset, 45), 6, 50, -1)
            cv2.circle(img, (35, 45), 3, 20, -1)
            cv2.circle(img, (65, 45), 3, 20, -1)
            # Nose
            cv2.circle(img, (50, 60), 4, 140, -1)
            # Mouth
            cv2.ellipse(img, (50 + eye_offset, 73), (12, 6), 0, 0, 180, 100, -1)

            # Apply slight Gaussian blur for realism
            img = cv2.GaussianBlur(img, (3, 3), 0)

            img_path = person_dir / f"img_{j+1}.jpg"
            cv2.imwrite(str(img_path), img)

        print(f"  Created {name} with 6 images")

    # Create demo logs
    entry_log = Path("logs/entry_log.csv")
    exit_log = Path("logs/exit_log.csv")

    for path in [entry_log, exit_log]:
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Name", "Status", "Timestamp", "Camera"])

    # Write some history
    now = datetime.now()
    with open(entry_log, "a", newline="") as ef, open(exit_log, "a", newline="") as xf:
        entry_writer = csv.writer(ef)
        exit_writer = csv.writer(xf)

        for i, name in enumerate(demo_users):
            # Entry event
            entry_time = now - timedelta(hours=random.randint(1, 4), minutes=random.randint(0, 59))
            entry_writer.writerow([name, "IN", entry_time.strftime("%Y-%m-%d %H:%M:%S"), "Entry Camera"])

            # Exit event (for some)
            if i > 0:
                exit_time = entry_time + timedelta(hours=random.randint(1, 2))
                exit_writer.writerow([name, "OUT", exit_time.strftime("%Y-%m-%d %H:%M:%S"), "Exit Camera"])

    print("  Created demo logs")
    print("\nDemo data created! Run 'python app.py' to start the server.")
    print("Note: Demo users use synthetic images - real camera registration gives better accuracy.")


if __name__ == "__main__":
    create_demo_data()
