# app.py
import streamlit as st
import pytesseract
import cv2
import numpy as np
from PIL import Image
import re
import json

# =========================
# CONFIGURATION
# =========================
SIGN_ORDER = ["PI", "AR", "TA", "GE", "CN", "LE", "VI", "LI", "SC", "SG", "CP", "AQ"]

BOX_COORDS = {
    "PI": (0.00, 0.00, 0.25, 0.25),
    "AR": (0.25, 0.00, 0.50, 0.25),
    "TA": (0.50, 0.00, 0.75, 0.25),
    "GE": (0.75, 0.00, 1.00, 0.25),
    "AQ": (0.00, 0.25, 0.25, 0.50),
    "CN": (0.75, 0.25, 1.00, 0.50),
    "CP": (0.00, 0.50, 0.25, 0.75),
    "LE": (0.75, 0.50, 1.00, 0.75),
    "SG": (0.00, 0.75, 0.25, 1.00),
    "SC": (0.25, 0.75, 0.50, 1.00),
    "LI": (0.50, 0.75, 0.75, 1.00),
    "VI": (0.75, 0.75, 1.00, 1.00)
}

PLANET_REGEX = r"(Su|Mo|Ma|Me|Ju|Ve|Sa|Ra|Ke)(\s*R)?"
LAGNA_REGEX = r"\b(As|Asc|L|Lagna)\b"

# =========================
# FUNCTIONS
# =========================
def preprocess_crop(crop_img):
    """Convert to grayscale and apply adaptive thresholding."""
    gray = crop_img.convert("L")
    img_cv = np.array(gray)
    thresh = cv2.adaptiveThreshold(
        img_cv, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 11, 2
    )
    return thresh

def extract_planets(text):
    """Extract planets with optional retrograde marking."""
    planets_found = []
    for m in re.finditer(PLANET_REGEX, text):
        planet = m.group(1)
        if m.group(2) and "R" in m.group(2):
            planet += " R"
        planets_found.append(planet)
    return planets_found

def detect_lagna(text):
    """Return True if Lagna marker found."""
    return bool(re.search(LAGNA_REGEX, text, re.IGNORECASE))

def parse_chart(image):
    """Parse chart image into structured JSON."""
    w, h = image.size
    sign_boxes = {s: {"planets": [], "is_lagna": False} for s in SIGN_ORDER}

    for sign, (rx1, ry1, rx2, ry2) in BOX_COORDS.items():
        x1, y1, x2, y2 = int(rx1 * w), int(ry1 * h), int(rx2 * w), int(ry2 * h)
        crop = image.crop((x1, y1, x2, y2))
        processed_crop = preprocess_crop(crop)
        text = pytesseract.image_to_string(processed_crop, config="--psm 6").strip()

        planets = extract_planets(text)
        is_lagna = detect_lagna(text)

        sign_boxes[sign]["planets"] = planets
        sign_boxes[sign]["is_lagna"] = is_lagna

    lagna_sign = next((s for s, v in sign_boxes.items() if v["is_lagna"]), "")

    house_mapping = {}
    if lagna_sign:
        lagna_index = SIGN_ORDER.index(lagna_sign)
        for i in range(12):
            house_mapping[str(i + 1)] = SIGN_ORDER[(lagna_index + i) % 12]

    return {
        "chart_style": "south_indian",
        "image_quality_notes": "",
        "sign_boxes": sign_boxes,
        "lagna_sign": lagna_sign,
        "house_mapping": house_mapping
    }

# =========================
# STREAMLIT APP
# =========================
st.title("South Indian Rāśi Chart Parser")
st.write("Upload a South Indian style chart image to get structured JSON output.")

uploaded_file = st.file_uploader("Choose a chart image", type=["png", "jpg", "jpeg"])

if uploaded_file is not None:
    image = Image.open(uploaded_file)
    result = parse_chart(image)

    st.subheader("Parsed JSON")
    st.json(result)

    json_str = json.dumps(result, indent=2)
    st.download_button(
        label="Download JSON",
        data=json_str,
        file_name="chart_output.json",
        mime="application/json"
    )
