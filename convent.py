
from PIL import Image
import serial
import time
import struct
from pathlib import Path
import textwrap 
import random
import vlc 
import threading
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import webbrowser
import textwrap

# --- variables --- # 
PORT = "COM3"
BAUD = 115200

PRINTER_WIDTH = 384
CHUNK_SIZE = 32
CHARS_PER_LINE = 32
BASE_DIR = Path(__file__).parent

LOGO_PATH = BASE_DIR / "logo_image.png"
REC1_ICON_PATH = BASE_DIR / "rec1_image.png"
REC2_ICON_PATH = BASE_DIR / "rec1_image.png"
REC3_ICON_PATH = BASE_DIR / "rec1_image.png"

# dict for what to print for each of the cases' metrics 
METRIC_FORMATS = {
    # const
    "hr": ("Heart Rate", "bpm", 0),
    "hrv": ("Heart Rate Variability (RMSSD)", "ms", 0),
    "resp": ("Respiratory Rate", "breaths/min", 0),
    "temp": ("Skin Temperature", "C", 1),
    "eda": ("Electrodermal Activity", "uS", 1),

    # case 1
    "sympathetic": ("Sympathetic Activation Index", "%", 0),
    "nervous_distress": ("Nervous System Distress Index", "%", 0),
    "autonomic_recovery": ("Autonomic Recovery Latency", "s", 1),

    # case 2
    "spo2": ("Blood Oxygen Saturation (SpO2)", "%", 0),
    "breath_variability": ("Respiratory Variability", "%", 1),
    "respiratory_recovery": ("Respiratory Recovery Time", "s", 1),

    # case 3
    "pupil": ("Mean Pupil Diameter", "mm", 1),
    "light_response": ("Pupillary Light Response Latency", "ms", 0),
    "light_adaptation": ("Light Adaptation Response", "%", 0),
    "circadian_phase": ("Circadian Phase Deviation", "h", 1),

    # case 4
    "auditory": ("Auditory Localization Accuracy", "%", 0),
    "habituation": ("Auditory Habituation Rate", "%", 0),
    "auditory_recovery": ("Auditory Recovery Time", "s", 1),

    # case 5
    "plantar": ("Plantar Skin Temperature", "C", 1),
    "tactile": ("Tactile Sensitivity Threshold", "score", 0),
    "contact_response": ("Terrestrial Contact Response Latency", "s", 1),

    # case 6
    "blink": ("Blink Rate", "blinks/min", 0),
    "fixation": ("Near-Field Fixation Duration", "s", 1),
    "gaze": ("Gaze Transition Frequency", "/min", 0),

    # case 7
    "conductance_response": ("Skin Conductance Response Amplitude", "uS", 1),
    "stimulus_recovery": ("Environmental Stimulus Recovery Time", "s", 1),
}
# dict for what to print for each of the cases
CASES = {
    # case 1 (sylvatic retreat)
    1: {
        "metrics": {
            "hr": (82, 86),
            "hrv": (21, 26),
            "resp": (18, 21),
            "temp": (31.0, 31.4),
            "eda": (7.2, 8.4),

            "sympathetic": (72, 81),
            "nervous_distress": (79, 86),
            "autonomic_recovery": (8.2, 12.6),
        },
        "index": {
            "name": "Ecological Sensory Deprivation Index",
            "range": (84, 88),
        },

        "treatment": "Sylvatic Retreat",

        "description": [
            "Private access to a protected mature forest ecosystem",
            "Unrestricted access to diverse ecological stimuli and natural soundscapes",
            "Respiratory protection provided for outdoor particulate exposure",
            "Six-hour forest immersion within designated Botani reserve",
        ],

        "closing": [
            "Allow nature to restore what the modern environment demands.",
        ],

        "icon": "rec1_image.png",
        "video": "video_no_voice.mp4",
    },

    # case 2 (respira immersion)
    2: {
        "metrics": {
            "hr": (85, 91),
            "hrv": (16, 22),
            "resp": (22, 26),
            "temp": (30.5, 31.1),
            "eda": (8.5, 9.8),

            "spo2": (92, 96),
            "breath_variability": (18.0, 27.0),
            "respiratory_recovery": (6.5, 11.0),
        },
        "index": {
            "name": "Respiratory Environmental Stress Index",
            "range": (76, 80),
        },

        "treatment": "Respira Immersion",

        "description": [
            "Indoor immersion within a synthetic botanical environment",
            "Engineered vegetation with integrated air-filtration systems",
            "99.9% targeted airborne particulate filtration",
            "Precisely regulated temperature, humidity, and atmospheric composition",
            "Extended exposure to simulated forest-derived phyton compounds",
        ],

        "closing": [
            "Breathe beyond the limits of your environment.",
        ],

        "icon": "rec1_image.png",
        "video": "video_no_voice.mp4",
    },

    # case 3 (solar recalibration therapy)
    3: {
        "metrics": {
            "hr": (69, 75),
            "hrv": (24, 30),
            "resp": (16, 19),
            "temp": (30.8, 31.3),
            "eda": (3.8, 5.0),

            "pupil": (2.8, 3.5),
            "light_response": (280, 430),
            "light_adaptation": (64, 82),
            "circadian_phase": (2.1, 4.8),
        },
        "index": {
            "name": "Circadian Desynchronization Index",
            "range": (87, 91),
        },

        "treatment": "Solar Recalibration Therapy",

        "description": [
            "Scheduled exposure to natural daylight within a controlled solar environment",
            "Access to naturally occurring light spectra through solar-transmissive domes",
            "Personalized light-exposure duration based on your circadian profile",
            "Designed to support sleep-wake alignment and daytime alertness",
        ],

        "closing": [
            "Allow your body to rediscover the rhythms it was designed to follow.",
        ],

        "icon": "rec1_image.png",
        "video": "video_no_voice.mp4",
    },

    # case 4 (melodic nature therapy)   
    4: {
        "metrics": {
            "hr": (78, 84),
            "hrv": (19, 25),
            "resp": (19, 23),
            "temp": (30.7, 31.2),
            "eda": (7.6, 8.9),

            "auditory": (48, 63),
            "habituation": (67, 84),
            "auditory_recovery": (7.0, 13.0),
        },

        "index": {
            "name": "Acoustic Ecological Deprivation Index",
            "range": (79, 83),
        },

        "treatment": "Melodic Nature Therapy",

        "description": [
            "Personalized acoustic immersion at the Botani Auditorial Therapeutic Centre",
            "Localized recordings of birdsong, wind, water, and wildlife",
            "60-minute exposure to curated ecological soundscapes",
            "Sanctuary Tier access to rare and archived species recordings",
        ],

        "closing": [
            "Restore your natural frequency.",
        ],

        "icon": "rec1_image.png",
        "video": "video_no_voice.mp4",
    },

    # case 5 (terrestrial contact therapy)
    5: {
        "metrics": {
            "hr": (73, 79),
            "hrv": (28, 34),
            "resp": (14, 18),
            "temp": (31.7, 32.2),
            "eda": (3.2, 4.4),

            "plantar": (29.4, 31.2),
            "tactile": (38, 57),
            "contact_response": (2.4, 5.8),
        },

        "index": {
            "name": "Terrestrial Contact Deficit",
            "range": (71, 75),
        },

        "treatment": "Terrestrial Contact Therapy",

        "description": [
            "Supervised access to the Botani Viridian Dome",
            "Direct tactile contact with soil, grass, stone, and moss",
            "20-minute terrestrial sensory exposure",
            "Vegetation maintained at standardized height of 2 in.",
            "Surface moisture and irregularity maintained within approved tolerances",
        ],

        "closing": [
            "Reconnect with the ground beneath you.",
        ],

        "icon": "rec1_image.png",
        "video": "video_no_voice.mp4",
    },

    # case 6 (horizon)
    6: {
        "metrics": {
            "hr": (76, 82),
            "hrv": (22, 28),
            "resp": (16, 20),
            "temp": (30.8, 31.4),
            "eda": (5.0, 6.3),

            "blink": (9, 13),
            "pupil": (2.8, 3.5),
            "fixation": (4.2, 7.8),
            "gaze": (14, 26),
        },

        "index": {
            "name": "Ocular Horizon Depletion Index",
            "range": (85, 89),
        },

        "treatment": "Horizon Restoration",

        "description": [
            "Supervised access to the Botani Vista Greenhouse",
            "Extended viewing corridors with layered botanical environments",
            "25-minute uninterrupted exposure to distant sightlines",
            "Panoramic viewing sectors available through Sanctuary Tier access",
            "Visual environments calibrated for spatial depth and horizon exposure",
        ],

        "closing": [
            "Your visual wellness deserves room to grow.",
        ],

        "icon": "rec1_image.png",
        "video": "video_no_voice.mp4",
    },

    # case 7 (rainfall)
    7: {
        "metrics": {
            "hr": (87, 94),
            "hrv": (14, 20),
            "resp": (21, 25),
            "temp": (30.3, 30.9),
            "eda": (9.2, 11.3),

            "conductance_response": (1.8, 4.6),
            "stimulus_recovery": (12.0, 24.0),
            "breath_variability": (21.0, 34.0),
        },

        "index": {
            "name": "Environmental Weather Aversion Index",
            "range": (74, 78),
        },

        "treatment": "Rainfall Reset",

        "description": [
            "Controlled precipitation immersion at the Botani Hydrotherapy Centre",
            "Simulated rainfall, ambient precipitation acoustics, and humidity exposure",
            "20-minute guided weather acclimatization session",
            "Climate-controlled environment with monitored exposure conditions",
            "Personalized precipitation intensity based on sensory comfort profile",
            "Recommended exposure intensity: Level 02",
        ],

        "closing": [
            "Experience the benefits of weather, without the risk.",
        ],

        "icon": "rec1_image.png",
        "video": "video_no_voice.mp4",
    },
}

# --- functions --- # 

# converting image 
def prepare_image(image_path):
    img = Image.open(image_path).convert("RGB")

    # resize to printer width
    #height = round(img.height * PRINTER_WIDTH / img.width)

    #img = img.resize((PRINTER_WIDTH, height),Image.Resampling.LANCZOS)

    # make sure its black-and-white, not greyscale 
    img = img.convert("L")
    img = img.convert("1", dither=Image.Dither.NONE)

    return img


# --- ESC/POS cmds (communication w/ printer) --- #

def printer_reset():
    return b"\x1B\x40"  # ESC @

def set_line_spacing(n):
    return b"\x1B\x33" + bytes([n])

def align_left():
    return b"\x1B\x61\x00"  # ESC a 0

def align_center():
    return b"\x1B\x61\x01"  # ESC a 1

def bold_on():
    return b"\x1B\x45\x01"  # ESC E 1

def bold_off():
    return b"\x1B\x45\x00"  # ESC E 0

def text_size_normal():
    return b"\x1D\x21\x00"  # GS ! 0

def text_size_double():
    return b"\x1D\x21\x11"  # Double width + height

def text_size_smaller(): 
    return b"\x1B\x4D\x01"

def feed_paper(lines=3):
    return b"\x1B\x64" + bytes([lines])  # ESC d n

def text_bytes(text):
    # Basic ASCII-safe encoding for initial tests
    return text.encode("ascii", errors="replace")

# img raster encode 
def image_to_escpos(img):
    width, height = img.size
    width_bytes = (width + 7) // 8

    pixels = img.load()
    raster = bytearray()

    for y in range(height):
        for x_byte in range(width_bytes):
            byte = 0

            for bit in range(8):
                x = x_byte * 8 + bit

                if x < width and pixels[x, y] == 0:
                    byte |= (1 << (7 - bit))

            raster.append(byte)

    # GS v 0 raster cmd
    header = bytes([
        0x1D, 0x76, 0x30, 0x00,
        width_bytes & 0xFF,
        (width_bytes >> 8) & 0xFF,
        height & 0xFF,
        (height >> 8) & 0xFF
    ])
    return header + raster


def image_file_to_bytes(image_path):
    img = prepare_image(image_path)
    return image_to_escpos(img)

# --- assembling receipt! --- #
# generate the random metric vals from the given ranges of the case 
def generate_metrics(case):
    metrics = {}
    for key, value_range in case["metrics"].items():
        if key == "temp":
            metrics[key] = round(random.uniform(*value_range), 1)
        elif key == "pupil":
            metrics[key] = round(random.uniform(*value_range), 1)
        elif key in ("eda", "spo2"):
            metrics[key] = round(random.uniform(*value_range), 1)
        else:
            metrics[key] = random.randint(*value_range)
    return metrics


def print_line(text):
    return text_bytes(text + "\n")

def print_paragraph(text):
    wrapped = textwrap.wrap(
        text,
        width=CHARS_PER_LINE,
        break_long_words=False,
        break_on_hyphens=False
    )

    result = bytearray()

    for line in wrapped:
        result += print_line(line)

    result += print_line("")  # blank line
    return bytes(result)

def print_bullet(text):
    wrapped = textwrap.wrap(text, width=CHARS_PER_LINE - 2, break_long_words=False, break_on_hyphens=False)
    result = bytearray()

    for i, line in enumerate(wrapped):
        if i == 0:
            result += print_line("* " + line)
        else:
            result += print_line("  " + line)

    return bytes(result)

def print_metrics(metrics):
    result = bytearray()
    for key, value in metrics.items():
        if key not in METRIC_FORMATS:
            continue
        label, unit, decimals = METRIC_FORMATS[key]
        if decimals > 0:
            value = f"{value:.{decimals}f}"
        else:
            value = str(value)
        result += print_line(f"{label}: {value} {unit}")
    return bytes(result)

def build_receipt(case_id):
    case = CASES[case_id]
    metrics = generate_metrics(case)

    receipt = bytearray()

    # reset printer at beginning of receipt
    receipt += printer_reset()
    receipt += set_line_spacing(16)
    receipt += text_size_normal()

    # logo/header
    receipt += align_center()
    receipt += image_file_to_bytes(LOGO_PATH)

    # scan results (metrics)
    receipt += bold_on()
    receipt += print_line("Scan Results")
    receipt += bold_off()

    receipt += text_size_smaller()

    receipt += align_left()
    receipt += print_metrics(metrics)
    receipt += print_line("")

    #index 
    index_value = random.randint(*case["index"]["range"])
    index_name = case["index"]["name"]

    receipt += print_line("")
    receipt += bold_on()
    receipt += print_paragraph(f"{index_name}: {index_value}%")
    receipt += bold_off()
    receipt += print_line("")

    # treatment 
    receipt += text_size_normal()
    receipt += align_center()
    receipt += print_line("Recommended Treatment:")

    receipt += text_size_smaller()
    # image for recommended treatment 
    icon_path = BASE_DIR / case["icon"]
    receipt += image_file_to_bytes(icon_path)

    # description of treatment 
    receipt += align_left()
    for item in case["description"]:
        receipt += print_bullet(item)

    # closing texts
    for item in case["closing"]:
        receipt += print_paragraph(item)
    receipt += print_paragraph("Restorative gains may diminish with continued exposure to synthetic environments following treatment.")
    receipt += print_paragraph("Receive another NaturaSense scan in 14 days.")
    # advertise subscription 
    receipt += bold_on()
    receipt += print_line("BOTANI SANCTUARY TIER SUBSCRIPTION")
    receipt += bold_off()

    receipt += print_bullet("Priority booking access across Botani facilities")
    receipt += print_bullet("Unlimited NaturaSense wellness scans")
    receipt += print_line("")
    receipt += print_paragraph("An investment in your natural wellness is an investment in your future self.")

    # end of receipt !
    receipt += feed_paper(3)
    return bytes(receipt), metrics


# --- serial transfer stuff --- #
def read_serial_line(ser, deadline):
    while time.monotonic() < deadline:
        line = ser.readline().decode(errors="ignore").strip()

        if line:
            return line

    raise TimeoutError("timed out waiting for arduino response")

def wait_for_ack(ser, timeout=10):
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        line = ser.readline().decode(errors="ignore").strip()

        if line == "ACK":
            return

        elif line == "ERROR":
            raise RuntimeError("arduino: transfer error")

        elif line == "TRIGGER":
            print("arduino: button trigger received during transfer")

        elif line:
            print("arduino:", line)

    raise TimeoutError("timeout waiting for ACK")


def send_print_data(ser, data):
    ser.write(b"DAT")
    ser.write(struct.pack("<I", len(data)))

    for i in range(0, len(data), CHUNK_SIZE):
        chunk = data[i:i + CHUNK_SIZE]

        ser.write(bytes([len(chunk)]))
        ser.write(chunk)

        wait_for_ack(ser)

    #wait for completion msg 
    deadline = time.monotonic() + 10

    while time.monotonic() < deadline:
        line = ser.readline().decode(errors="ignore").strip()

        if line == "DONE":
            print("printer data transmission complete.")
            return

        elif line == "ERROR":
            raise RuntimeError("arduino: transfer error")

        elif line == "TRIGGER":
            print("arduino: button trigger received during transfer")

        elif line:
            print("arduino:", line)

    raise TimeoutError("timeout waiting for DONE")

# video stuff
def play_video(video_filename):
    print(f"playing video: {video_filename}")

    VIDEO_FINISHED.clear()
    VIDEO_STATE["video"] = video_filename

    # wait until browser reports video ended
    while not VIDEO_FINISHED.wait(timeout=0.2):
        pass

    print("video finished, projector should be black no w")



VIDEO_STATE = {"video": None}
VIDEO_FINISHED = threading.Event()
class PlayerHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path == "/status":
            response = json.dumps(VIDEO_STATE).encode()

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", len(response))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(response)

        elif self.path == "/":
            self.serve_file(BASE_DIR / "player.html", "text/html")

        elif self.path.startswith("/video/"):
            filename = self.path.split("/video/", 1)[1]
            allowed_videos = {case["video"] for case in CASES.values()}
            if filename not in allowed_videos:
                self.send_error(404)
                return

            video_path = BASE_DIR / filename
            if not video_path.exists():
                self.send_error(404, "video not found")
                return

            self.serve_file(video_path, "video/mp4")

        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == "/ended":
            VIDEO_STATE["video"] = None
            VIDEO_FINISHED.set()

            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()
        else:
            self.send_error(404)

    def serve_file(self, path, content_type):
        data = path.read_bytes()

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", len(data))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format, *args):
        # ignore browser request crap in python terminal
        pass


def start_player_server():
    server = ThreadingHTTPServer(("127.0.0.1", 8000),PlayerHandler)
    thread = threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    print("player server running")
    return server

# --- main program flow --- #
if __name__ == "__main__":
    player_server = start_player_server()

    # open projector player 
    webbrowser.open("http://127.0.0.1:8000")

    try:
        with serial.Serial(PORT, BAUD, timeout=1) as ser:

            time.sleep(2.5)
            ser.reset_input_buffer()

            print("arduino ready.")
            print("waiting for button press...")

            while True:
                line = ser.readline().decode(
                    errors="ignore"
                ).strip()

                if line == "TRIGGER":
                    print("button pressed, generating receip...")

                    case_id = random.choice(list(CASES.keys()))

                    # play video 
                    video_path = CASES[case_id]["video"]
                    play_video(video_path)

                    # printing receipt 
                    receipt_data, metrics = build_receipt(case_id)
                    print( f"selected case: {case_id} - "f"{CASES[case_id]['treatment']}")
                    print(f"receipt size: {len(receipt_data)} bytes")
                    print("generated metrics:", metrics)
                    send_print_data(ser, receipt_data)
                    print("receipt sent to printer.")
                    print("waiting for button press...")

                elif line:
                    print("arduino:", line)

    except serial.SerialException as e:
        print("serial connection error:", e)

    except KeyboardInterrupt:
        print("exited ")

    finally:
        player_server.shutdown()
        player_server.server_close()

