"""Fine-tune CS LokalMart: Qwen2.5-3B-Instruct + LoRA via Unsloth.
Jalankan di GPU (Colab T4 / Kaggle). Lihat README.md di folder ini.
"""

# pip install unsloth (Colab: !pip install unsloth[colab-new])

from unsloth import FastLanguageModel
import torch

MODEL_NAME = "unsloth/Qwen2.5-3B-Instruct"  # HF hub id
MAX_SEQ = 2048
DATA = "dataset_cs_lokalmart.jsonl"  # upload ke direktori kerja

model, tokenizer = FastLanguageModel.from_pretrained(
    model_name=MODEL_NAME,
    max_seq_length=MAX_SEQ,
    dtype=None,            # auto
    load_in_4bit=True,
)

model = FastLanguageModel.get_peft_model(
    model,
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    bias="none",
    use_gradient_checkpointing="unsloth",
    random_state=42,
)

from unsloth.chat_templates import get_chat_template
tokenizer = get_chat_template(tokenizer, chat_template="qwen-2.5")

from datasets import load_dataset

def to_text(batch):
    texts = []
    for conv in batch["messages"]:
        texts.append(
            tokenizer.apply_chat_template(
                [{"role": m["role"], "content": m["content"]} for m in conv],
                tokenize=False, add_generation_prompt=False,
            )
        )
    return {"text": texts}

ds = load_dataset("json", data_files=DATA, split="train")
ds = ds.map(to_text, batched=True, remove_columns=ds.column_names)

from trl import SFTTrainer
from transformers import TrainingArguments

trainer = SFTTrainer(
    model=model,
    tokenizer=tokenizer,
    train_dataset=ds,
    dataset_text_field="text",
    max_seq_length=MAX_SEQ,
    args=TrainingArguments(
        output_dir="cs-lokalmart-lora",
        per_device_train_batch_size=2,
        gradient_accumulation_steps=8,
        num_train_epochs=3,
        learning_rate=2e-4,
        warmup_ratio=0.05,
        logging_steps=10,
        save_strategy="epoch",
        bf16=torch.cuda.is_bf16_supported(),
        fp16=not torch.cuda.is_bf16_supported(),
        report_to="none",
    ),
)
trainer.train()

# Export GGUF (untuk Ollama)
model.save_pretrained_gguf("cs-lokalmart-gguf", tokenizer, quantization_method="q4_k_m")
print("Selesai. File GGUF ada di cs-lokalmart-gguf/")
