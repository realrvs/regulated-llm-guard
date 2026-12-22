# ADR-002: Prompt Guard 2 — Local Deployment
## Статус
Accepted
## Контекст
L2-уровень использует Prompt Guard 2 (86M) для семантической детекции инъекций. Вопрос: локальный деплой (inference on-prem) vs API-вызов (external service). Связан с TM-008 (Model Tampering), NFR-SEC-002, NFR-001.
## Решение
**Локальный деплой Prompt Guard 2 86M.**

Prompt Guard 2 загружается как локальная модель (HuggingFace transformers), inference выполняется на CPU/GPU внутри сервера.

```python
from transformers import AutoModelForSequenceClassification, AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained("facebook/prompt-guard-86m")
model = AutoModelForSequenceClassification.from_pretrained("facebook/prompt-guard-86m")

def l2_filter(prompt: str) -> float:
    inputs = tokenizer(prompt, return_tensors="pt")
    outputs = model(**inputs)
    return outputs.logits.softmax(dim=-1)[0][1].item()  # injection probability
```

## Последствия
**Плюсы:**
- Нет зависимости от внешнего API — работает offline
- Данные не покидают периметр (152-ФЗ compliance)
- Задержка ~74ms на CPU, ~20ms на GPU
- Нет cost per request

**Минусы:**
- RAM overhead ~300MB для модели
- CPU inference медленнее GPU (74ms vs 20ms)
- Model integrity — требуется проверка signed weights

**Риски:**
- RAM > 1GB → **Митигация:** model quantization (INT8), shared memory между workers
- Model tampering → **Митигация:** SHA-256 checksum при загрузке, signed weights

## Альтернативы
| Альтернатива | Отклонена | Причина |
|---|---|---|
| API-вызов (HuggingFace Inference API) | Да | Данные покидают периметр (152-ФЗ violation), cost per request |
| Собственная модель | Да | Требуется обучение, maintenance, GPU для inference |
