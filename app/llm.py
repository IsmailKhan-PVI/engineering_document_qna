from functools import lru_cache
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from .config import QWEN_MODEL, MAX_NEW_TOKENS


@lru_cache(maxsize=1)
def get_qwen():
    tokenizer = AutoTokenizer.from_pretrained(QWEN_MODEL)
    model = AutoModelForCausalLM.from_pretrained(
        QWEN_MODEL,
        torch_dtype="auto",
        device_map="auto",
    )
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
