# 🎙️ AI Voice Translator

A **real-time AI-powered voice translation system** that listens continuously, translates speech across multiple languages, and plays back translated audio instantly.

---

## 🚀 Features

* 🎤 **Real-Time Voice Streaming** (continuous listening)
* 🌍 **Multi-Language Translation** (25+ languages)
* 🔊 **Text-to-Speech Output** with replay
* ⚡ **Instant Translation (No Delay Loop)**
* 🔄 **Language Swap Support**
* 🧠 **Transliteration Support** (for regional languages)
* 📊 **Live Character Count**
* 🕓 **Translation History with JSON Export**
* 🎯 **Voice Commands** (`stop`, `exit`, `quit`)
* 🎨 **Modern Dark UI (Tkinter-based)**

---

## 🛠️ Tech Stack

* **Python**
* **Tkinter** (GUI)
* **SpeechRecognition** (voice input)
* **gTTS** (text-to-speech)
* **Deep Translator** (translation API)
* **Threading** (real-time processing)

---

## 📂 Project Structure

```
AI-Voice-Translator/
│
├── main.py
├── requirements.txt
├── README.md
├── .gitignore
├── icon.png
├── LICENSE
└── translation_history.json
```

---

## ⚙️ Installation

### 1️⃣ Clone the repository

```
git clone https://github.com/MeRitisha/AI-Voice-Translator.git
cd AI-Voice-Translator
```

---

### 2️⃣ Create virtual environment

```
python -m venv env
env\Scripts\activate   # Windows
```

---

### 3️⃣ Install dependencies

```
pip install -r requirements.txt
```

---

### 4️⃣ Run the application

```
python main.py
```

---

## 🎮 Usage

1. Click **▶ Start**
2. Speak into your microphone
3. Get **instant translated output**
4. Audio will be played automatically
5. Say **"stop"** to end

---

## 📸 Screenshot

![App Screenshot](image.png)

---

## 💡 Key Highlights

* Built using **event-driven architecture**
* Uses **background audio streaming**
* Thread-safe UI updates
* Efficient file handling using UUID-based audio generation

---

## 🙌 Credits

Original base idea inspired from:
https://github.com/SamirPaulb/real-time-voice-translator

---

## 👩‍💻 Author

**Ritisha Duggempudi**

* GitHub: https://github.com/MeRitisha

---

## ⭐ Support

If you like this project, give it a ⭐ on GitHub!

---
