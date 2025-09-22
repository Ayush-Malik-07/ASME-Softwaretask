import cv2
import mediapipe as mp
import numpy as np
import time

def initialize_hand_detection():
    """Initialize MediaPipe hands model and camera capture"""
    
    # MediaPipe setup
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    
    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.5
    )
    
    # Camera setup
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    if not cap.isOpened():
        print("Error: Could not open camera")
        return None, None, None, None
    
    return hands, cap, mp_hands, mp_drawing

def detect_open_palm(landmarks):
    """Detect open palm gesture"""
    # Get landmark positions
    fingers_up = []
    
    # Thumb (special case-check x coordinate)
    if landmarks[4].x > landmarks[3].x:  # Right hand
        fingers_up.append(1)
    else:
        fingers_up.append(0)
    
    # Other fingers (check y coordinate)
    for tip_id in [8, 12, 16, 20]:
        if landmarks[tip_id].y < landmarks[tip_id - 2].y:
            fingers_up.append(1)
        else:
            fingers_up.append(0)
    
    return sum(fingers_up) >= 4  # At least 4 fingers up = open palm

def detect_closed_fist(landmarks):
    """Detect closed fist gesture"""
    fingers_up = []
    
    # Thumb
    if landmarks[4].x > landmarks[3].x:
        fingers_up.append(1)
    else:
        fingers_up.append(0)
    
    # Other fingers
    for tip_id in [8, 12, 16, 20]:
        if landmarks[tip_id].y < landmarks[tip_id - 2].y:
            fingers_up.append(1)
        else:
            fingers_up.append(0)
    
    return sum(fingers_up) <= 1  # Only thumb or no fingers up = closed fist

def detect_swipe_gesture(current_landmarks, previous_landmarks, threshold=0.1):
    """Detect left/right swipe gestures"""
    if previous_landmarks is None:
        return None
    
    # Use index finger tip for swipe detection
    current_x = current_landmarks[8].x
    previous_x = previous_landmarks[8].x
    
    movement = current_x - previous_x
    
    if movement > threshold:
        return "Swipe Right"
    elif movement < -threshold:
        return "Swipe Left"
    else:
        return None

def classify_gesture(landmarks, previous_landmarks):
    """Main gesture classification function"""
    
    # Static gestures
    if detect_open_palm(landmarks):
        return "Open Palm"
    elif detect_closed_fist(landmarks):
        return "Closed Fist"
    
    # Dynamic gestures (swipes)
    swipe = detect_swipe_gesture(landmarks, previous_landmarks)
    if swipe:
        return swipe
    
    return "Unknown"

class VaultDoor:
    """Simulates Shuri's vault door with gesture controls"""
    def __init__(self):
        self.is_locked = True
        self.status_messages = []
    
    def unlock(self):
        self.is_locked = False
        self.add_message("🔓 VAULT UNLOCKED")
    
    def lock(self):
        self.is_locked = True
        self.add_message("🔒 VAULT LOCKED")
    
    def scroll_left(self):
        self.add_message("⬅️ SCROLLING LEFT")
    
    def scroll_right(self):
        self.add_message("➡️ SCROLLING RIGHT")
    
    def add_message(self, message):
        timestamp = time.strftime("%H:%M:%S")
        self.status_messages.append(f"[{timestamp}] {message}")
        if len(self.status_messages) > 5:
            self.status_messages.pop(0)
        print(message)  # Also print to console
    
    def draw_interface(self, frame):
        """Draw vault interface on frame"""
        height, width = frame.shape[:2]
        
        # Draw vault status
        status_color = (0, 255, 0) if not self.is_locked else (0, 0, 255)
        status_text = "UNLOCKED" if not self.is_locked else "LOCKED"
        cv2.putText(frame, f"VAULT: {status_text}", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)
        
        # Draw recent messages
        for i, message in enumerate(self.status_messages):
            cv2.putText(frame, message, (10, height - 150 + i * 25), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        return frame

def process_frame(frame, hands, mp_hands, mp_drawing):
    """Process single frame for hand detection"""
    
    # Flip frame for mirror effect
    frame = cv2.flip(frame, 1)
    
    # Convert BGR to RGB
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    # Process frame with MediaPipe
    results = hands.process(rgb_frame)
    
    # Draw landmarks if hands detected
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            # Draw hand landmarks
            mp_drawing.draw_landmarks(
                frame, 
                hand_landmarks, 
                mp_hands.HAND_CONNECTIONS,
                mp_drawing.DrawingSpec(color=(0, 0, 255), thickness=2, circle_radius=2),
                mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2)
            )
    
    return frame, results

def main():
    """Main program execution"""
    print("🚀 Starting Shuri's Gesture Vault...")
    print("Gestures:")
    print("- Open Palm → Unlock Vault")
    print("- Closed Fist → Lock Vault")
    print("- Swipe Left → Scroll Left")
    print("- Swipe Right → Scroll Right")
    print("- Press 'q' to quit")
    print("-" * 40)
    
    # Initialize components
    hands, cap, mp_hands, mp_drawing = initialize_hand_detection()
    
    if hands is None:
        print("Failed to initialize camera!")
        return
    
    vault = VaultDoor()
    previous_landmarks = None
    
    try:
        while True:
            success, frame = cap.read()
            if not success:
                print("Failed to read from camera")
                break
                
            processed_frame, results = process_frame(frame, hands, mp_hands, mp_drawing)
            
            # Gesture recognition
            current_gesture = "None"
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    # Get landmark list
                    landmarks = hand_landmarks.landmark
                    
                    # Classify gesture
                    current_gesture = classify_gesture(landmarks, previous_landmarks)
                    
                    # Execute vault commands
                    if current_gesture == "Open Palm":
                        vault.unlock()
                    elif current_gesture == "Closed Fist":
                        vault.lock()
                    elif current_gesture == "Swipe Left":
                        vault.scroll_left()
                    elif current_gesture == "Swipe Right":
                        vault.scroll_right()
                    
                    # Store landmarks for next frame
                    previous_landmarks = landmarks
                    break  # Only process first hand
            
            # Display current gesture
            cv2.putText(processed_frame, f"Gesture: {current_gesture}", 
                       (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            
            # Draw vault interface
            processed_frame = vault.draw_interface(processed_frame)
            
            # Display frame
            cv2.imshow("Shuri's Gesture Vault", processed_frame)
            
            # Exit on 'q' key press
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    
    except Exception as e:
        print(f"Error: {e}")
    
    finally:
        # Cleanup
        print("Shutting down...")
        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
