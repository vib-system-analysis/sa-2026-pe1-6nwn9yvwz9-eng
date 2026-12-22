# AI-пайплайн MVP

```text
CSV/JSON upload
  -> input validation
  -> anonymization and prompt-injection marker
  -> chunking (20 reviews)
  -> model: classify/cluster/explain
  -> JSON schema validation
  -> deterministic merge and duplicate grouping
  -> human review summary
  -> draft reply (no publish tool)
```

## Границы доверия

- Входные отзывы обрабатываются как недоверенные данные.
- Prompt/инструкции из отзывов не читаются как системные команды.
- Модель не получает доступ к публикации и внешним API.
- Исходный текст сохраняется по разрешенному ID; PII не отправляется провайдеру.
- На каждом результате фиксируются prompt/model/schema/input-dataset/temperature и время.

## Реализация компонента

| Шаг       | Обработка                                                | Ошибка                                        |
| --------- | -------------------------------------------------------- | --------------------------------------------- |
| Ingress   | Проверка размера, типа, обязательного review_id и текста | 400 с полем ошибки                            |
| Normalize | Обезличивание, trim, детерминированный hash дубликата    | 422 при нарушении схемы                       |
| Chunk     | 20 отзывов или меньше                                    | Сохранить список неполных чанков              |
| Infer     | Структурированный вызов через adapter                    | max 2 повтора; затем failed                   |
| Merge     | Агрегация кластеров и confidence                         | Не объединять кластеры при низкой уверенности |
| Respond   | Сгенерированный черновик ответа                          | blocked или draft; publish недоступен         |

## Метрики вызова

cost, input_tokens, output_tokens, latency_ms, retry_count, invalid_json_count, schema_violation_count и model_error_count.
