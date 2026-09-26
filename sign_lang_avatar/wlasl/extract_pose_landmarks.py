import cv2
import mediapipe as mp
import json
import os
import time

# =========================
# FOLDERS
# =========================

video_folder = "../sign_videos"
output_folder = "landmarks"

os.makedirs(output_folder, exist_ok=True)

# =========================
# MEDIAPIPE HOLISTIC
# =========================

mp_holistic = mp.solutions.holistic

holistic = mp_holistic.Holistic(

    static_image_mode=False,

    model_complexity=1,

    smooth_segmentation=True,

    smooth_landmarks=True,

    refine_face_landmarks=False,

    min_detection_confidence=0.5,

    min_tracking_confidence=0.5
)

# =========================
# VIDEO LIST
# =========================

videos = [
    "book.mp4",
    "drink.mp4",
    "no.mp4"
]

# =========================
# BODY RELATIVE FUNCTION
# =========================

def relative_to_shoulder(
    landmark_list,
    shoulder,
    chest_z,
    shoulder_width
):
    output = []

    # Prevent divide-by-zero
    shoulder_width = max(
        shoulder_width,
        0.0001
    )

    for lm in landmark_list:

        # =========================
        # BODY-RELATIVE NORMALIZED
        # =========================

        x = (
            lm.x - shoulder.x
        ) / shoulder_width

        y = (
            lm.y - shoulder.y
        ) / shoulder_width

        z = lm.z / shoulder_width

        # =========================
        # DEPTH CLAMP
        # =========================

        if z > chest_z:
            z = chest_z

        output.append([
            float(x),
            float(y),
            float(z)
        ])

    return output

# =========================
# PROCESS VIDEOS
# =========================

for video in videos:

    print("\n========================")
    print("Processing:", video)
    print("========================")

    video_path = os.path.join(
        video_folder,
        video
    )

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():

        print("ERROR: Could not open video")

        continue

    fps = cap.get(cv2.CAP_PROP_FPS)

    total_frames = int(
        cap.get(cv2.CAP_PROP_FRAME_COUNT)
    )

    print("FPS:", fps)
    print("Total Frames:", total_frames)

    frames = []

    frame_count = 0

    pose_detected = 0
    left_hand_detected = 0
    right_hand_detected = 0

    start_time = time.time()

    # =========================
    # READ VIDEO
    # =========================

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        frame_count += 1

        if frame_count % 20 == 0:

            print(
                f"{video} | Frame: {frame_count}"
            )

        try:

            # =========================
            # RESIZE
            # =========================

            h, w = frame.shape[:2]

            scale = 1280 / max(w, h)

            frame = cv2.resize(

                frame,

                (
                    int(w * scale),
                    int(h * scale)
                )
            )

            # =========================
            # RGB
            # =========================

            frame_rgb = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            frame_rgb.flags.writeable = False

            # =========================
            # PROCESS
            # =========================

            results = holistic.process(
                frame_rgb
            )

        except Exception as e:

            print("Processing error:", e)

            continue

        # =========================
        # FRAME DATA
        # =========================

        frame_data = {

            "frame_index": frame_count,

            "timestamp":
                cap.get(
                    cv2.CAP_PROP_POS_MSEC
                ) / 1000.0,

            "pose": [],

            "left_hand": [],

            "right_hand": []
        }

        # =========================
        # POSE LANDMARKS
        # =========================

        if results.pose_landmarks:

            pose_detected += 1

            pose_landmarks = (
                results
                .pose_landmarks
                .landmark
            )

            # =========================
            # SAVE POSE
            # =========================

            frame_data["pose"] = [

                [
                    float(lm.x),
                    float(lm.y),
                    float(lm.z)
                ]

                for lm in pose_landmarks
            ]

            # =========================
            # SHOULDERS
            # =========================

            left_shoulder = pose_landmarks[11]
            right_shoulder = pose_landmarks[12]

            # =========================
            # SHOULDER WIDTH
            # =========================

            shoulder_width = abs(
                left_shoulder.x -
                right_shoulder.x
            )

            # =========================
            # CHEST DEPTH
            # =========================

            chest_z = (
                left_shoulder.z +
                right_shoulder.z
            ) * 0.5

            # =========================
            # LEFT HAND
            # =========================

            if results.left_hand_landmarks:

                left_hand_detected += 1

                left_hand_landmarks = (

                    results
                    .left_hand_landmarks
                    .landmark
                )

                frame_data["left_hand"] = (

                    relative_to_shoulder(

                        left_hand_landmarks,

                        left_shoulder,

                        chest_z,

                        shoulder_width
                    )
                )

            # =========================
            # RIGHT HAND
            # =========================

            if results.right_hand_landmarks:

                right_hand_detected += 1

                right_hand_landmarks = (

                    results
                    .right_hand_landmarks
                    .landmark
                )

                frame_data["right_hand"] = (

                    relative_to_shoulder(

                        right_hand_landmarks,

                        right_shoulder,

                        chest_z,

                        shoulder_width
                    )
                )

        frames.append(frame_data)

    cap.release()

    # =========================
    # SAVE JSON
    # =========================

    output_file = (
        video.rsplit(".", 1)[0]
        + ".json"
    )

    output_path = os.path.join(
        output_folder,
        output_file
    )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(

            {
                "video": video,

                "fps": fps,

                "total_frames": total_frames,

                "frames": frames
            },

            f,

            indent=2
        )

    # =========================
    # FINAL STATS
    # =========================

    end_time = time.time()

    print("\nFinished:", video)

    print(
        "Pose detected frames:",
        pose_detected
    )

    print(
        "Left hand detected frames:",
        left_hand_detected
    )

    print(
        "Right hand detected frames:",
        right_hand_detected
    )

    print(
        "Saved JSON:",
        output_path
    )

    print(
        "Processing time:",
        round(
            end_time - start_time,
            2
        ),
        "seconds"
    )

# =========================
# CLEANUP
# =========================

holistic.close()

print("\nAll processing complete.")