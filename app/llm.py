from functools import lru_cache
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from .config import QWEN_MODEL, MAX_NEW_TOKENS, QWEN_QUANTIZATION

# Below this much VRAM, a 4B model in bf16 (~8 GB) won't fit, so "auto" quantizes to 4-bit.
FULL_PRECISION_MIN_VRAM_GB = 10


@lru_cache(maxsize=1)
def get_qwen():
    tokenizer = AutoTokenizer.from_pretrained(QWEN_MODEL)
    kwargs = {"torch_dtype": "auto", "device_map": "auto"}

    if torch.cuda.is_available():
        vram_gb = torch.cuda.get_device_properties(0).total_memory / 1024**3
        mode = QWEN_QUANTIZATION
        if mode == "auto":
            mode = "none" if vram_gb >= FULL_PRECISION_MIN_VRAM_GB else "4bit"
        if mode in ("4bit", "8bit"):
            kwargs["quantization_config"] = (
                BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_quant_type="nf4",
                    bnb_4bit_compute_dtype=torch.bfloat16,
                )
                if mode == "4bit"
                else BitsAndBytesConfig(load_in_8bit=True)
            )
            kwargs["device_map"] = {"": 0}
            kwargs.pop("torch_dtype")
        print(f"Qwen: CUDA ({vram_gb:.1f} GB VRAM), quantization={mode}")
    else:
        print("Qwen: CUDA not available, running on CPU")

    model = AutoModelForCausalLM.from_pretrained(QWEN_MODEL, **kwargs)
    return tokenizer, model


def answer_question(question: str, sources: list[dict]) -> str:
    tokenizer, model = get_qwen()

    context_parts = []
    for i, source in enumerate(sources, start=1):
        page = source.get("page")
        headings = " > ".join(source.get("headings") or [])
        label = f"Source {i}: {source['document']}"
        if page is not None:
            label += f", page {page}"
        if headings:
            label += f", section {headings}"
        context_parts.append(f"[{label}]\n{source['text']}")

    context = "\n\n".join(context_parts)

    messages = [
        {
            "role": "system",
            "content": (
                "You answer questions about engineering documents. "
                "Use only the supplied context. If the context does not contain "
                "the answer, say that the document context does not provide enough "
                "information. Do not invent values. Mention source pages when useful."
            ),
        },
        {
            "role": "user",
            "content": f"Context:\n{context}\n\nQuestion: {question}",
        },
    ]

    inputs = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
    ).to(model.device)

    with torch.inference_mode():
        outputs = model.generate(**inputs, max_new_tokens=MAX_NEW_TOKENS)

    generated = outputs[0][inputs["input_ids"].shape[-1]:]
    return tokenizer.decode(generated, skip_special_tokens=True).strip()
