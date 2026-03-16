import os
import base64
import json
import anthropic
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
ANTHROPIC_KEY = os.environ["ANTHROPIC_KEY"]

client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)

PROMPT = "Analiza esta imagen de comida. Devuelve SOLO un JSON sin backticks ni markdown con este formato exacto: {\"plato\": \"nombre del plato\", \"items\": [{\"nombre\": \"...\", \"cantidad\": \"...\", \"calorias\": 0}], \"total_calorias\": 0, \"proteinas_g\": 0, \"carbohidratos_g\": 0, \"grasas_g\": 0, \"nota\": \"...\"}. Si no hay comida devuelve: {\"error\": \"No se detecto comida\"}"

async def handle_photo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Analizando tu plato... 🍽️")
    photo = await update.message.photo[-1].get_file()
    img_bytes = await photo.download_as_bytearray()
    img_b64 = base64.standard_b64encode(img_bytes).decode()

    resp = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1000,
        messages=[{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": img_b64}},
            {"type": "text", "text": PROMPT}
        ]}]
    )

    try:
        data = json.loads(resp.content[0].text)
    except Exception:
        await update.message.reply_text("No pude interpretar la imagen. Intenta con otra foto.")
        return

    if "error" in data:
        await update.message.reply_text(data["error"])
        return

    items_txt = "\n".join([
        "  - " + i["nombre"] + " (" + i["cantidad"] + "): " + str(i["calorias"]) + " kcal"
        for i in data["items"]
    ])

    msg = (
        "Plato: " + data["plato"] + "\n\n" +
        items_txt + "\n\n" +
        "Total: " + str(data["total_calorias"]) + " kcal\n" +
        "Proteinas: " + str(data["proteinas_g"]) + "g | " +
        "Carbos: " + str(data["carbohidratos_g"]) + "g | " +
        "Grasas: " + str(data["grasas_g"]) + "g\n\n" +
        data.get("nota", "")
    )
    await update.message.reply_text(msg)

async def handle_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Mandame una foto de tu plato y te digo las calorias.")

app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
app.add_handler(MessageHandler(filters.TEXT, handle_text))
app.run_polling()
