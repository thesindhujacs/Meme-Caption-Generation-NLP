import base64
import io
import os
import datetime
import csv
from openai import OpenAI
from PIL import Image, ImageDraw, ImageFont
import gradio as gr

# ---------------- CONFIG ----------------
API_KEY = "API KEY"  # ⚠️ Replace with your OpenAI key

FONT_PATH = "C:/Windows/Fonts/seguiemj.ttf"  # Adjust for your system
FONT_SIZE = 42
LINE_SPACING = 10
MARGIN = 20
OUTPUT_FOLDER = "saved_memes"
LOG_FILE = os.path.join(OUTPUT_FOLDER, "meme_log.csv")
# ----------------------------------------

client = OpenAI(api_key=API_KEY)

# ---------- Helper Functions ------------
def encode_image(image):
    buffered = io.BytesIO()
    image.save(buffered, format="JPEG")
    return base64.b64encode(buffered.getvalue()).decode("utf-8")

def generate_meme_caption(image):
    """Generate a short, funny meme-style caption for an image."""
    base64_image = encode_image(image)
    prompt = (
        "You are a meme caption generator. Look at the image and write a single funny, "
        "relatable caption like those seen on memes. Keep it short and witty (max 15 words). "
        "Use humor, sarcasm, or internet-style exaggeration. You can use emojis or lowercase for comedic effect. "
        "Don’t describe the image literally — make a joke that matches its vibe."
    )
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                ]
            }
        ]
    )
    return response.choices[0].message.content.strip()

def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    for word in words:
        if not lines:
            lines.append(word)
        else:
            test_line = lines[-1] + " " + word
            bbox = draw.textbbox((0, 0), test_line, font=font)
            if bbox[2] > max_width:
                lines.append(word)
            else:
                lines[-1] = test_line
    return lines

def add_caption_below(image, caption):
    img = image.convert("RGB")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(FONT_PATH, FONT_SIZE)
    except:
        font = ImageFont.load_default()
    max_text_width = img.width - 2 * MARGIN
    lines = wrap_text(draw, caption, font, max_text_width)
    bbox = draw.textbbox((0, 0), "A", font=font)
    line_height = bbox[3] - bbox[1]
    total_text_height = line_height * len(lines) + LINE_SPACING * (len(lines) - 1) + MARGIN
    new_img = Image.new("RGB", (img.width, img.height + total_text_height), "white")
    new_img.paste(img, (0, 0))
    draw = ImageDraw.Draw(new_img)
    y_text = img.height + MARGIN // 2
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        text_width = bbox[2] - bbox[0]
        x_text = (img.width - text_width) / 2
        draw.text((x_text, y_text), line, font=font, fill="black")
        y_text += line_height + LINE_SPACING
    return new_img

# --------- Main Meme Logic ---------
def make_meme(image):
    if image is None:
        return None, "Please upload or capture an image first."
    caption = generate_meme_caption(image)
    meme = add_caption_below(image, caption)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"meme_{timestamp}.jpg"
    output_path = os.path.join(OUTPUT_FOLDER, filename)
    meme.save(output_path)
    log_exists = os.path.exists(LOG_FILE)
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not log_exists:
            writer.writerow(["filename", "caption", "timestamp"])
        writer.writerow([filename, caption, timestamp])
    return meme, f"{caption}\n\n(Saved as: {filename})"

# --------------- PRETTY GRADIO UI ----------------
css = """
body {background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%) !important;}
.gradio-container {max-width: 700px !important; margin: auto !important;}
h1, h2, h3, p {text-align: center !important;}
.gr-button {border-radius: 10px !important;}
.gr-image, .gr-textbox {border-radius: 12px !important; box-shadow: 0 4px 10px rgba(0,0,0,0.1);}
"""

with gr.Blocks(theme="soft", css=css) as app:
    gr.Markdown("<h1>😂 Meme Caption Generator</h1>")
    gr.Markdown("<p>Upload or capture a photo — let AI turn it into a meme-worthy caption!</p>")

    image_input = gr.Image(
        type="pil",
        label="Upload or Capture Image",
        sources=["upload", "webcam"],
        elem_id="image_input"
    )

    generate_btn = gr.Button("🎨 Generate Meme", variant="primary")

    meme_output = gr.Image(type="pil", label="Generated Meme", elem_id="meme_output")
    caption_output = gr.Textbox(label="Funny Caption", lines=2)

    generate_btn.click(make_meme, inputs=image_input, outputs=[meme_output, caption_output])

    gr.Markdown("<p style='text-align:center; font-size:14px;'>💾 Your memes are automatically saved in the <b>saved_memes</b> folder.</p>")

if __name__ == "__main__":
    app.launch(share=True)
