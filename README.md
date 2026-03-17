# 🌍 NLP-Driven Disease Surveillance & Translation System
> **An Intelligent, Offline-First System for Extracting, Summarizing, and Translating Epidemic Intelligence.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/downloads/)
[![Model: NLLB-200](https://img.shields.io/badge/Model-NLLB--200-violet)](https://huggingface.co/facebook/nllb-200-distilled-600M)
[![Framework: FastAPI](https://img.shields.io/badge/Framework-FastAPI-005571)](https://fastapi.tiangolo.com/)

---

## 📌 1. Purpose & Scenario: The "Monday Morning" Problem
### Tl;dr: Turning Noise into Signal
Public health officials often face an "Information Gap." They have **too much data** but **too little intelligence**.

### 📝 The Scenario
It is Monday morning. An epidemiologist receives **500 raw text reports** from rural Primary Health Centers (PHCs).
*   **Report 1**: "Routine immunization complete."
*   **Report 2**: "ANC checkup camp held."
*   **Report 147**: *"Patient presented with loose watery stools, 3 episodes. Stool sample sent to DPHL. Village X reports similar cases. Chlorination pills distributed."*

### ❌ The Challenge
1.  **Ambiguity**: The report doesn't say "Cholera". It describes symptoms. A keyword search for "Cholera" would fail.
2.  **Volume**: Finding report #147 among 500 routine updates is like finding a needle in a haystack.
3.  **Language Barrier**: This report is in English. The field worker in that village speaks **Marathi**.

### ✅ The Solution
This system automates the entire pipeline:
1.  **Ingests** the raw text.
2.  **Expands Knowledge**: Understands that "loose watery stools" = "Diarrhea" (Potential Cholera).
3.  **Extracts Intelligence**: Identifies "Village X" (Location), "Chlorination" (Action), and calculates a Severity Score (High).
4.  **Synthesizes** a journalistic summary: *"Potential Cholera Cluster in Village X."*
5.  **Translates** it instantly into Marathi (`mar_Deva`) for the local worker.

---

## 🚀 2. Key Features

| Feature | Description |
| :--- | :--- |
| **🔎 Grammar-Based Mining** | Uses **POS Tagging** (Verbs + Nouns) to extract specific actions (e.g., "distributed ORS") while ignoring generic boilerplate texts. |
| **🧠 Deterministic Intelligence** | Uses **WordNet** for synonym expansion, ensuring zero hallucinations. If a text says "emesis", the system knows it means "vomiting". |
| **📊 Smart Severity Scoring** | assigning a urgency score (0-100) based on a weighted formula: `(Deaths * 25) + (Cases * 0.5)`. |
| **🗣️ Location-Aware Translation** | Automatically detects the Indian state (e.g., "Assam") and translates the summary to the regional language (`asm_Beng`) using the **NLLB-200** model. |
| **📢 Hybrid TTS** | Reads the translated summary aloud using a hybrid approach (Browser Native + Google TTS Fallback) for accessibility in low-literacy areas. |
| **📍 Interactive Visualization** | Plots outbreaks on a Leaflet map with **Spatial Jittering** (random offset) to prevent overlapping markers in high-density areas. |

---

## 🏗️ 3. System Architecture

This diagram illustrates the complete data flow from the raw unstructured input to the final multi-modal output.

```mermaid
flowchart TD
    %% Define Styles with Professional Palette
    classDef input fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,rx:5;
    classDef process fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px,rx:10;
    classDef decision fill:#fff3e0,stroke:#e65100,stroke-width:2px,shape:diamond;
    classDef storage fill:#eceff1,stroke:#37474f,stroke-width:2px,shape:cylinder;
    classDef model fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,shape:hexagon;
    classDef ui fill:#fff,stroke:#333,stroke-width:2px,stroke-dasharray: 5 5;

    %% Data Flow
    User([👤 Raw Health Report]) -->|Input Text| PRE[📝 Preprocessing]
    
    subgraph NLP [Phase 1: The NLP Pipeline]
        PRE -->|Clean | LEMMA[🧹 Lemmatization]
        LEMMA -->|Keywords| WNET{{🧠 WordNet Knowledge}}
        WNET -->|Synonyms| EXTRACT[🔍 Extraction Logic]
        
        EXTRACT -->|Regex/NER| LOC[📍 Locality Miner]
        EXTRACT -->|POS Tagging| ACT[⚡ Action Miner]
        EXTRACT -->|Math Formula| SEV[📊 Severity Calc]
    end

    subgraph DATA [Phase 2: Structured Data]
        LOC & ACT & SEV --> NARR[📝 Narrative Generator]
        NARR -->|JSON Object| DB[(📄 news_data.json)]
    end

    subgraph TRANS [Phase 3: Translation Service]
        DB -->|Fetch| FRONT[🖥️ Frontend app.js]
        FRONT -->|POST /translate| API[📡 FastAPI Server]
        API -->|Detect State| LOGIC{Logic: Map State?}
        LOGIC -->|Yes: e.g. Marathi| NLLB{{🤖 NLLB-200 Model}}
        LOGIC -->|No: Hindi| NLLB
        NLLB -->|Translated Text| API
    end

    API -->|Response| FRONT
    FRONT -->|Leaflet JS| MAP[🗺️ Interactive Map]
    FRONT -->|gTTS API| TTS[🔊 Audio Output]

    %% Apply Classes
    class User input;
    class PRE,LEMMA,EXTRACT,LOC,ACT,SEV,NARR,API,FRONT process;
    class LOGIC decision;
    class DB storage;
    class WNET,NLLB model;
    class MAP,TTS ui;
```

---

## 🔬 4. Technical Deep Dive: The NLP Pipeline (`summarize_outbreaks.py`)
This script utilizes a **deterministic, rule-based approach** rather than an LLM. This ensures **zero hallucinations**—essential for medical intelligence where accuracy is paramount.

### A. Preprocessing & Normalization
*   **Regex Cleaning**: Text is lowercased and stripped of special characters using `[^a-zA-Z0-9\s]`.
*   **Boilerplate Stoplist**: A domain-specific "stoplist" removes administrative jargon that clouds meaning.
    *   *Removed Terms*: `cases`, `reported`, `presented`, `district`, `village`, `patient`, `surveillance`, `total`.
*   **Lemmatization**: Uses `WordNetLemmatizer` to reduce words to their base form.
    *   *Example*: "Chlorinated", "Chlorination" -> **"Chlorinate"**. This ensures the system recognizes the action regardless of tense.

### B. Knowledge Expansion (The "Brain")
Standard keyword matching fails if a report uses synonyms. We solve this with **WordNet**.
1.  **Seeds**: We manually define core concept seeds: `{'fever', 'vomiting', 'rash', 'chlorination', 'fogging'}`.
2.  **Expansion Loop**: The system iterates `wordnet.synsets(seed)` to find all valid synonyms.
    *   *Seed*: `vomiting` -> *Synonyms*: `emesis`, `puking`, `regurgitation`.
3.  **Result**: The system can now detect a "Fever" outbreak even if the report only mentions "high temperature" or "pyrexia".

### C. Intelligence Extraction (NER & POS)
How do we find *where* it happened and *what* was done?

#### 1. Named Entity Recognition (Locality)
*   **Priority 1 (Heuristic)**: Regex search for `([Name]) + (Village|PHC|Ward|Colony)`. This is highly accurate for rural Indian reports.
    *   *Example*: "At **Rampur Village**, cases found..."
*   **Priority 2 (MaxEnt Model)**: Fallback to NLTK's `ne_chunk` (Maximum Entropy Classifier) to find `GPE` (Geo-Political Entity) tags if no specific village keyword is found.
*   **Logic**: `Best Location` = Longest Specific Match (Village > PHC > District).

#### 2. Action Mining (Grammar-Based Extraction)
We don't just look for action keywords; we look for **action grammar**.
*   **Pattern**: `Verb (VB*)` + `Noun (NN*)`.
*   **Blacklist Filter**: We discard generic pairs like "was reported" or "cases found".
*   **Selection Hierarchy**:
    1.  **Specific Actions**: `chlorination`, `fogging`, `vaccination` (High Priority).
    2.  **Dynamic Actions**: Any valid `Verb+Noun` pair that isn't blacklisted (e.g., "distributed ORS").
    3.  **Generic Actions**: `investigation`, `survey` (Low Priority, used only as a fallback).

### D. Severity & Pathogen Scoring
*   **Severity Algorithm**:
    ```python
    severity = min(100, (deaths * 25) + (cases * 0.5))
    if deaths > 0:
        severity = max(severity, 50) # Fatalities imply Critical status
    ```
*   **Pathogen Specificity Upgrade**:
    *   If a report describes symptoms of "Acute Diarrheal Disease" (Generic), but `Lab Results` extraction finds keywords like "vibrio" or "cholera", the system **automatically rewrites** the headline from "Diarrheal Outbreak" to **"Cholera Outbreak"**.

---

## 🤖 5. Technical Deep Dive: The Translation Engine (`translation_service.py`)
We use a **local inference server** to ensure privacy and offline capability (no data sent to Cloud APIs).

### The Model: NLLB-200 (Distilled)
*   **Architecture**: Transformer (Seq2Seq).
*   **Size**: 600 Million Parameters (Distilled from 54B).
*   **Capabilities**: Translates between 200+ languages directly.
*   **Inference**: Running on PyTorch with `max_length=400` tokens.

### Smart State-to-Language Mapping
The system automatically determines the target language based on the outbreak location found in the text.
*   **Logic**:
    ```python
    STATE_LANG_MAP = {
        "Maharashtra": "mar_Deva", # Marathi
        "Karnataka": "kan_Knda",   # Kannada
        "Punjab": "pan_Guru",      # Punjabi
        "Kerala": "mal_Mlym",      # Malayalam
        "Assam":  "asm_Beng",      # Assamese
        "Odisha": "ory_Orya",      # Odia
        ...
    }
    ```
*   **Fallback**: If the state is unknown or maps to the Hindi belt (UP, MP, Bihar), it defaults to `hin_Deva`.

### Hybrid Text-to-Speech (TTS)
1.  **Primary**: Browser `SpeechSynthesis` API (free, offline, zero-latency).
2.  **Fallback**: If the browser lacks the regional voice (e.g., Assamese is often missing in Chrome), the frontend calls the `/tts` backend endpoint.
3.  **Backend TTS**: Uses `gTTS` (Google Translate TTS wrapper) to generate an MP3 stream on the fly.
    *   *Hack*: Maps NLLB codes (`asm_Beng`) to gTTS ISO codes (`as`) dynamically.

---

## 6. Auxiliary NLP Components
*   **Spatial Jittering**: In the frontend map (`app.js`), coordinates are slightly randomized (`lat + random(-0.01, 0.01)`) so that multiple outbreaks in the same district don't overlap and hide each other.
*   **Taxonomy Categorization**: Diseases are grouped into **Water Borne**, **Vector Borne**, **Airborne**, or **Zoonotic** based on a keyword taxonomy map during the summarization phase.

---

## 🛠️ Installation & Setup

### Prerequisite
*   python 3.9+
*   Node.js (Optional, only for dev)
*   Top-end CPU or NVIDIA GPU (Recommended for faster translation)

### 1. Install Dependencies
```bash
pip install nltk fastapi uvicorn transformers torch gtts requests
```

### 2. Download NLTK Data
The script automatically checks for NLTK data, but you can manually download:
```python
import nltk
nltk.download('punkt')
nltk.download('wordnet')
nltk.download('averaged_perceptron_tagger')
nltk.download('maxent_ne_chunker')
nltk.download('words')
```

### 3. Run the Backend
```bash
python news_feed/translation_service.py
# Server starts at http://127.0.0.1:8000
```

### 4. Run the Pipeline
```bash
python summarize_outbreaks.py
# Processes extracted.json -> updates news_feed/news_data.json
```

### 5. Launch Frontend
Simply open `news_feed/index.html` in your browser (or use Live Server).
