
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

# --- variables --- # 
PORT = "COM6"
BAUD = 115200

PRINTER_WIDTH = 384
CHUNK_SIZE = 32
CHARS_PER_LINE = 32
BASE_DIR = Path(__file__).parent

LOGO_PATH = BASE_DIR / "logo_image.png"
REC1_ICON_PATH = BASE_DIR / "rec1_image.png"
REC2_ICON_PATH = BASE_DIR / "rec1_image.png"
REC3_ICON_PATH = BASE_DIR / "rec1_image.png"

# dict for what to print for each of the cases 
CASES = {
    # case 1
    1: {
        # each case will have ranges to randomly pick some vals from for the scan data
        "metrics": {
            "hr": (80, 85),
            "hrv": (20, 25),
            "resp": (18, 21),
            "temp": (31.0, 31.3),
            "sensory": (81, 86),
            "vagal": (85, 91),
            "ocular": (48, 56),
            "circadian": (44, 50),
            "recovery": (19, 23),
        },

        "concern": "Environmental overstimulation/ autonomic exhaustion",

        "treatment": "Sylvatic Retreat",

        "description": [
            "Private access to a protected mature forest ecosystem",
            "Uninterrupted access to diverse ecological stimuli, sensory variation, and natural soundscapes",
            "Respiratory protection against outdoor pollutants provided",
            "Designed to reduce autonomic load and restore cognitive clarity",
        ],

        "closing": [
            "Allow nature to restore what the modern environment demands.",
        ],


        "icon": "rec1_image.png",
        "video": "video_no_voice.mp4"
    },

    # case 2
    2: {
        "metrics": {
            "hr": (82, 88),
            "hrv": (18, 25),
            "resp": (23, 26),
            "temp": (30.5, 31.3),
            "sensory": (70, 79),
            "vagal": (69, 78),
            "ocular": (55, 68),
            "circadian": (38, 44),
            "recovery": (24, 30),
        },

        "concern": "Environmental respiratory stress",

        "treatment": "Respira Immersion",

        "description": [
            "Indoor immersion within an engineered botanical environment ",
            "Synthetic botanical systems replicating the restorative properties of forest environments",
            "99.9% airborne contaminant filtration",
            "Precisely regulated temperature and humidity",
            "Designed to boost respiratory wellness, immune performance, and cognitive function",
        ],

        "closing": [
            "Breathe beyond the limits of your environment.",
        ],
        "icon": "rec1_image.png",
        "video": "video_no_voice.mp4"
    },

    # case 3
    3: {
        "metrics": {
            "hr": (72, 76),
            "hrv": (24, 28),
            "resp": (16, 20),
            "temp": (30.5, 31.3),
            "sensory": (55, 62),
            "vagal": (50, 60),
            "ocular": (70, 77),
            "circadian": (84, 90),
            "recovery": (24, 30),
        },

        "concern": "Circadian disruption/ artificial light dependence",

        "treatment": "Solar Recalibration Therapy",

        "description": [
            "Scheduled access to natural daylight within a controlled solar environment",
            "Exposure to naturally-occurring light spectra through solar-transmissive domes",
            "Calibrated to support biological rhythm alignment ",
            "Designed to improve sleep quality, daytime alertness and performance, and restorative efficiency",
        ],

        "closing": [
            "Allow your body to rediscover the rhythms it was designed to follow.",
        ],
        "icon": "rec1_image.png",
        "video": "video_no_voice.mp4"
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
    ranges = case["metrics"]
    return {
        "hr": random.randint(*ranges["hr"]),
        "hrv": random.randint(*ranges["hrv"]),
        "resp": random.randint(*ranges["resp"]),
        "temp": round(random.uniform(*ranges["temp"]), 1),
        "sensory": random.randint(*ranges["sensory"]),
        "vagal": random.randint(*ranges["vagal"]),
        "ocular": random.randint(*ranges["ocular"]),
        "circadian": random.randint(*ranges["circadian"]),
        "recovery": random.randint(*ranges["recovery"]),
    }
import textwrap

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

    result += print_line(f"Heart Rate: {metrics['hr']} bpm")
    result += print_line(f"Heart Rate Variability: {metrics['hrv']} ms")
    result += print_line(f"Respiratory Rate: {metrics['resp']} breaths/min")
    result += print_line(f"Skin Temperature: {metrics['temp']:.1f} C")
    result += print_line(f"Sensory Load Index: {metrics['sensory']}%")
    result += print_line(f"Vagal-Autonomic Exhaustion: {metrics['vagal']}%")
    result += print_line(f"Ocular Horizon Deprivation: {metrics['ocular']}%")
    result += print_line(f"Circadian Desynchronization: {metrics['circadian']}%")
    result += print_line(f"Enviro. Recovery Potential: {metrics['recovery']}%")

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

    receipt += bold_on()
    receipt += print_line("Primary concern:")
    receipt += bold_off()

    receipt += print_paragraph(case["concern"])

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

