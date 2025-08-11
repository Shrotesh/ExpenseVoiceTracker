import speech_recognition as sr
import pandas as pd
from datetime import datetime, timedelta
import re

CSV_FILE = "expenses_temp.csv"


num_words = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven":7, "eight":8, "nine":9,
    "ten": 10, "eleven":11, "twelve":12, "thirteen":13, "fourteen":14,
    "fifteen":15, "sixteen":16, "seventeen":17, "eighteen":18, "nineteen":19,
    "twenty":20, "thirty":30, "forty":40, "fifty":50, "sixty":60,
    "seventy":70, "eighty":80, "ninety":90
}

def words_to_number(words):
    total = 0
    i = 0
    while i < len(words):
        w = words[i]
        if w in num_words:
            if i+1 < len(words) and words[i+1] in num_words and num_words[w] < 30:
                total += num_words[w] + num_words[words[i+1]]
                i += 2
            else:
                total += num_words[w]
                i += 1
        else:
            i += 1
    return total

def text_to_number(text):
    text = text.lower().strip()
    words = text.split()
    if not words:
        return None

    first = words[0]
    if first not in num_words:
        try:
            from word2number import w2n
            return w2n.word_to_num(text)
        except:
            try:
                return float(re.sub("[^0-9.]", "", text))
            except:
                return None

    first_num = num_words[first]
    last_num = words_to_number(words[1:]) if len(words) > 1 else 0

    return first_num * 100 + last_num

r = sr.Recognizer()

def listen_and_save():
    try:
        with sr.Microphone() as source:
            print("🎤 Speak your expense entry (or say 'stop' to exit):")
            r.adjust_for_ambient_noise(source)
            audio = r.listen(source, timeout=5, phrase_time_limit=7)  # Wait max 5s for phrase start, listen max 7s

        try:
            text = r.recognize_google(audio)
            print(f"📝 Heard: {text}")

            # Check if user said stop (anywhere in the phrase)
            if "stop" in text.lower().split():
                print("🛑 Stop command received. Exiting...")
                return False  # signal to stop listening

            if "," in text:
                parts = [p.strip().lower() for p in text.split(",")]
            else:
                parts = text.strip().lower().split()
            if len(parts) < 3:
                print("⚠ Please speak in format: item, amount, date (separated by commas)")
                return True  # continue listening

            item = parts[0]
            amount = text_to_number(parts[1])

            # Use ISO format YYYY-MM-DD for all dates
            if "today" in parts[2]:
                date = datetime.today().strftime("%Y-%m-%d")
            elif "yesterday" in parts[2]:
                date = (datetime.today() - timedelta(days=1)).strftime("%Y-%m-%d")
            else:
                try:
                    date = datetime.strptime(parts[2], "%d %B %Y").strftime("%Y-%m-%d")
                except:
                    date = datetime.today().strftime("%Y-%m-%d")

            if amount is None:
                print("⚠ Could not understand amount.")
                return True

            new_entry = pd.DataFrame([[item, amount, date]], columns=["Item", "Amount", "Date"])

            try:
                df = pd.read_csv(CSV_FILE, parse_dates=['Date'])
                df = pd.concat([df, new_entry], ignore_index=True)
            except FileNotFoundError:
                df = new_entry

            df.to_csv(CSV_FILE, index=False)
            print(f"✅ Added: {item}, {amount}, {date}")

        except sr.UnknownValueError:
            print("❌ Could not understand audio")
        except sr.RequestError as e:
            print(f"🔌 Error with Speech Recognition service: {e}")

    except sr.WaitTimeoutError:
        # No speech detected within timeout, silently continue
        pass

    return True  # continue listening

if __name__ == "__main__":
    print("🎧 Starting expense voice entry. Say 'stop' anytime to quit.")
    keep_listening = True
    while keep_listening:
        keep_listening = listen_and_save()
