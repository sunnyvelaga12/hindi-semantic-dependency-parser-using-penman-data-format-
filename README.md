# hindi-semantic-dependency-parser-using-penman-data-format-
using penman data format 


# Hindi Semantic Dependency Parser (SDP) 🇮🇳
### Powered by Qwen 2.5-3B & Unsloth

This project implements a high-performance semantic dependency parser for Hindi using a Fine-Tuned Qwen 2.5-3B model. It transforms Hindi sentences into PENMAN-style semantic graphs, handling complex linguistic features like sense tags (`_1`) and word alignments (`~X`).

---

## 🚀 Key Features
* **Model:** Qwen 2.5 3B (4-bit quantized via Unsloth).
* **Optimization:** Uses KV Caching for fast inference ($<5$ seconds per sentence).
* **Post-Processing:** Integrated **Bracket Fixer** to ensure 100% valid PENMAN syntax for evaluation scripts.
* **Prompting Strategy:** Few-Shot In-Context Learning for improved schema adherence.

---

## 📊 Evaluation Metrics (Latest Run)
The parser is evaluated on **Labeled Attachment Score (LAS)** and **Unlabeled Attachment Score (UAS)**.

f1- 44.37%
UAS-30.88%
LAS-25.77%
*Note: Current development focus is on improving the LAS by refining the few-shot prompt examples.*

---

## 🛠️ Installation & Setup

1. **Requirements:**
   - NVIDIA GPU (Tesla T4 or better)
   - Python 3.10+
   - Unsloth AI & Transformers

2. **Quick Install:**
```python
pip install unsloth[colab-new] @ git+[https://github.com/unslothai/unsloth.git](https://github.com/unslothai/unsloth.git)
pip install --no-deps xformers trl peft accelerate bitsandbytes