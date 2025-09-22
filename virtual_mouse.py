import cv2
import mediapipe as mp
import pyautogui
import numpy as np
import math
import time

# Disable PyAutoGUI failsafe
pyautogui.FAILSAFE = False

class VirtualMouse:
    def __init__(self):
        # Get screen dimensions
        self.screen_width, self.screen_height = pyautogui.size()
        
        # MediaPipe setup
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # Initialize hands detection
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.8,
            min_tracking_confidence=0.7
        )
        
        # Camera setup
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        # Smoothing variables
        self.prev_x, self.prev_y = 0, 0
        self.smoothing_factor = 5
        
        # Click detection variables
        self.is_clicking = False
        self.click_cooldown = 0
        self.previous_gesture = "None"
        
        print("🖱️  Virtual Mouse Initialized!")
        print("Screen Resolution:", self.screen_width, "x", self.screen_height)
    
    def calculate_distance(self, point1, point2):
        """Calculate distance between two points"""
        return math.sqrt((point1.x - point2.x)**2 + (point1.y - point2.y)**2)
    
    def smooth_coordinates(self, x, y):
        """Apply smoothing to reduce jitter"""
        smoothed_x = self.prev_x + (x - self.prev_x) / self.smoothing_factor
        smoothed_y = self.prev_y + (y - self.prev_y) / self.smoothing_factor
        
        self.prev_x, self.prev_y = smoothed_x, smoothed_y
        return int(smoothed_x), int(smoothed_y)
    
    def detect_gesture(self, landmarks):
        """CORRECTED gesture detection with proper pinch threshold"""
        
        # key points
        thumb_tip = landmarks[4]
        index_tip = landmarks[8]
        middle_tip = landmarks[12]
        ring_tip = landmarks[16]
        pinky_tip = landmarks[20]
        
        # joint points for comparison
        index_pip = landmarks[6]
        middle_pip = landmarks[10]
        ring_pip = landmarks[14]
        pinky_pip = landmarks[18]
        
        # PRIORITY 1: Check for pinch FIRST with CORRECTED threshold
        thumb_index_distance = self.calculate_distance(thumb_tip, index_tip)
        
        # INCREASED THRESHOLD** - Your pinch was 0.102, so threshold should be higher
        if thumb_index_distance < 0.12:  # Changed from 0.05 to 0.12
            return "Pinch"
        
        # Simple finger counting - only check main 4 fingers
        fingers_up = 0
        finger_states = []
        
        # Index finger
        index_up = index_tip.y < index_pip.y
        if index_up:
            fingers_up += 1
        finger_states.append(index_up)
        
        # Middle finger
        middle_up = middle_tip.y < middle_pip.y
        if middle_up:
            fingers_up += 1
        finger_states.append(middle_up)
        
        # Ring finger
        ring_up = ring_tip.y < ring_pip.y
        if ring_up:
            fingers_up += 1
        finger_states.append(ring_up)
        
        # Pinky finger
        pinky_up = pinky_tip.y < pinky_pip.y
        if pinky_up:
            fingers_up += 1
        finger_states.append(pinky_up)
        
        # Gesture Classification (Pinch already handled above)
        if fingers_up >= 3:  # 3 or more fingers up
            return "Open Palm"
        elif fingers_up == 1:  # Only one finger up
            if finger_states[0]:  # Index finger is up
                return "Index"
            else:
                return "Unknown"
        elif fingers_up == 2:  # Two fingers up
            return "Unknown"  # Could be peace sign etc
        elif fingers_up == 0:  # No fingers up
            return "Fist"
        else:
            return "Unknown"

    
    def move_cursor(self, index_tip):
        """Move mouse cursor based on index finger position"""
        
        # Conver to screen coordinates
        x = int((1 - index_tip.x) * self.screen_width)
        y = int(index_tip.y * self.screen_height)
        
        # Apply smoothing
        smooth_x, smooth_y = self.smooth_coordinates(x, y)
        
        # Move cursor
        pyautogui.moveTo(smooth_x, smooth_y)
        
        return smooth_x, smooth_y
    
    def handle_click_gesture(self, gesture, landmarks):
        """CORRECTED click handling"""
        current_time = time.time()
        
        # Cooldown to prevent rapid clicking
        if current_time - self.click_cooldown < 1.0:  # 1 second cooldown
            return
        
        # **FIXED CLICK MAPPING**
        if gesture == "Pinch" and self.previous_gesture != "Pinch":
            pyautogui.click()  # LEFT CLICK for pinch
            self.click_cooldown = current_time
            print("🖱️ Left Click!")
        
        elif gesture == "Fist" and self.previous_gesture != "Fist":
            pyautogui.rightClick()  # RIGHT CLICK for fist
            self.click_cooldown = current_time
            print("🖱️ Right Click!")
    
    def draw_interface(self, frame, gesture, cursor_pos=None, debug_info=None, distance_info=None):
        """Draw user interface on the frame with debug info"""
        height, width, _ = frame.shape
        
        # Gesture color coding
        gesture_colors = {
            "Open Palm": (0, 255, 0),      # Green
            "Fist": (0, 0, 255),           # Red
            "Pinch": (255, 0, 255),        # Magenta
            "Index": (255, 255, 0),        # Yellow
            "No Hand": (128, 128, 128),    # Gray
            "Unknown": (255, 128, 0)       # Orange
        }
        
        color = gesture_colors.get(gesture, (255, 255, 255))
        cv2.putText(frame, f"Gesture: {gesture}", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
        
        # Show debug info
        if debug_info is not None:
            cv2.putText(frame, f"Fingers Up: {debug_info}", (10, 70), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Show pinch distance for debugging
        if distance_info is not None:
            cv2.putText(frame, f"Pinch Distance: {distance_info:.3f}", (10, 110), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Show cursor position
        if cursor_pos:
            cv2.putText(frame, f"Cursor: ({cursor_pos[0]}, {cursor_pos[1]})", 
                       (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Show current action
        if gesture == "Open Palm":
            cv2.putText(frame, "ACTION: Moving Cursor", (10, 190), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        elif gesture == "Pinch":
            cv2.putText(frame, "ACTION: Left Click Ready", (10, 190), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
        elif gesture == "Fist":
            cv2.putText(frame, "ACTION: Right Click Ready", (10, 190), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        elif gesture == "Index":
            cv2.putText(frame, "ACTION: Cursor Frozen", (10, 190), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        
        # Instructions
        instructions = [
            "Open Palm (3+ fingers): Move Cursor",
            "Pinch (Thumb+Index close): LEFT Click",
            "Fist (No fingers up): RIGHT Click", 
            "Index only: Freeze cursor",
            "Press 'q' to quit"
        ]
        
        for i, instruction in enumerate(instructions):
            cv2.putText(frame, instruction, (10, height - 120 + i * 20), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1)
        
        return frame
    
    def run(self):
        """Main execution loop"""
        print("\n🚀 Starting Virtual Mouse...")
        print("=" * 60)
        print("CORRECTED GESTURES:")
        print("✋ Open Palm (3+ fingers up) → Move cursor")
        print("🤏 Pinch (Thumb touches index) → LEFT click") 
        print("✊ Fist (No fingers up) → RIGHT click")
        print("👆 Index finger only → Freeze cursor")
        print("=" * 60)
        print("Press 'q' to quit\n")
        
        try:
            while True:
                success, frame = self.cap.read()
                if not success:
                    print("Failed to read from camera")
                    break
                
                # Flip frame horizontally for mirror effect
                frame = cv2.flip(frame, 1)
                height, width, _ = frame.shape
                
                # Convert BGR to RGB for MediaPipe
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Process frame with MediaPipe
                results = self.hands.process(rgb_frame)
                
                gesture = "No Hand"
                cursor_pos = None
                debug_info = None
                distance_info = None
                
                # Process hand landmarks
                if results.multi_hand_landmarks:
                    for hand_landmarks in results.multi_hand_landmarks:
                        # Draw hand landmarks
                        self.mp_drawing.draw_landmarks(
                            frame, 
                            hand_landmarks, 
                            self.mp_hands.HAND_CONNECTIONS,
                            self.mp_drawing_styles.get_default_hand_landmarks_style(),
                            self.mp_drawing_styles.get_default_hand_connections_style()
                        )
                        
                        # Get landmarks
                        landmarks = hand_landmarks.landmark
                        
                        # Count fingers for debug
                        fingers_up = 0
                        if landmarks[8].y < landmarks[6].y: fingers_up += 1    # Index
                        if landmarks[12].y < landmarks[10].y: fingers_up += 1  # Middle
                        if landmarks[16].y < landmarks[14].y: fingers_up += 1  # Ring
                        if landmarks[20].y < landmarks[18].y: fingers_up += 1  # Pinky
                        debug_info = fingers_up
                        
                        # Calculate pinch distance for debug
                        thumb_index_distance = self.calculate_distance(landmarks[4], landmarks[8])
                        distance_info = thumb_index_distance
                        
                        # Detect gesture
                        gesture = self.detect_gesture(landmarks)
                        
                        # Handle gestures
                        if gesture == "Open Palm":
                            # Move cursor with index finger tip
                            index_tip = landmarks[8]
                            cursor_pos = self.move_cursor(index_tip)
                        
                        elif gesture in ["Pinch", "Fist"]:
                            # Handle clicking
                            self.handle_click_gesture(gesture, landmarks)
                        
                        # Store previous gesture
                        self.previous_gesture = gesture
                        break  # Only process first hand
                
                # Draw interface
                frame = self.draw_interface(frame, gesture, cursor_pos, debug_info, distance_info)
                
                # Display frame
                cv2.imshow('Virtual Mouse - Hand Gesture Control', frame)
                
                # Exit on 'q' key press
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
        
        except Exception as e:
            print(f"Error: {e}")
        
        finally:
            # Cleanup
            print("\n🛑 Shutting down Virtual Mouse...")
            self.cap.release()
            cv2.destroyAllWindows()

def main():
    """Initialize and run the Virtual Mouse system"""
    
    # Check if camera accessible
    test_cap = cv2.VideoCapture(0)
    if not test_cap.isOpened():
        print("❌ Error: Cannot access camera!")
        return
    test_cap.release()
    
    # Create and run Virtual Mouse
    virtual_mouse = VirtualMouse()
    virtual_mouse.run()

if __name__ == "__main__":
    main()
